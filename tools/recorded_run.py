#!/usr/bin/env python3
"""Record one solver run as a ``solvefs`` manifest.

``solvefs.SolveRecorder`` knows how to write a manifest; this wrapper is what
turns it into something a researcher can put in front of a real command: the
recorder is entered *before* the child starts, the child's output is relayed
live (line-buffered, no capture-and-print-at-the-end), silence is broken by a
heartbeat, progress lines are throttled, and the child's exit status decides
``status``.

What it refuses, and why
------------------------
A manifest is a provenance record: it exists so a number can be traced back to
the tree state that produced it.  Without ``git`` there is no ``HEAD``, no
``dirty`` set and no diff to pin, so the record would be evidence of an output
rather than of a result anyone can reproduce.  The wrapper therefore refuses to
run (exit ``2``, reason named on stderr) unless ``git`` is on ``PATH`` *and*
the repository root really is a worktree.

``--allow-no-git`` exists for the one honest exception: a run kept only to
compare against an archived number.  It is stamped ``[NO_GIT_STATE]`` on screen
and carries ``code.note``, which ``tools/solves.py verify`` reports as a
warning; such a record is reconstructed-grade, never first-class evidence.

Usage
-----
    python tools/recorded_run.py --spec specs/eigen2d_a.json -- \\
        python -m emfit.run --mesh m.json

    python tools/recorded_run.py --spec specs/eigen2d_a.json --dry-run -- \\
        python -m emfit.run --mesh m.json

    python tools/recorded_run.py --spec specs/eigen2d_a.json --force -- \\
        python -m emfit.run --mesh m.json

Restarting a command whose identical manifest already ``finished`` is a no-op
(``[skip] already recorded``), because restarting a two-hour solve only to
rewrite its record is not progress.  A deliberate *repeat* is a different
intention, and it is the evidence reproducibility rests on: ``--force`` records
it as an independent repeat -- a new manifest, no ``supersedes``, and the older
record left exactly as it was.  A match that is still ``running`` is superseded
with or without ``--force``: a killed attempt is not a repeat.

Spec keys (JSON object): ``slug``, ``family``, ``question``, ``gate``,
``on_pass``, ``on_fail`` (all required, as ``SolveRecorder`` wants them), plus
optional ``entrypoint``, ``config``, ``modules``, ``notes``, ``outputs`` (globs
resolved against ``--out-dir``, default the repository root), ``progress``
(``{"regex"}``; groups 1 and 2 are read as done/total), and a ``verdict`` block
in exactly ONE of two forms:

* one-sided ceiling/floor -- ``{"regex", "group": 1, "direction":
  "below"|"above", "threshold"}``: pass iff the captured number is ``<=`` /
  ``>=`` the threshold.
* two-sided reproducibility gate -- ``{"regex", "group": 1, "target", "tol"}``:
  pass iff ``abs(measured - target) <= tol``.  This is the form a *repeat* needs:
  the re-measured value must match a previously recorded one, so being too low
  fails exactly as loudly as being too high.  ``direction`` must be absent here
  (either side is a failure, so it would be noise).

The solve's own ``run.log`` is hashed as an output too (before any ``outputs``
glob), so the manifest proves what the solver actually printed.

Exit codes: ``0`` recorded (or skipped as already recorded, or recorded as a
forced repeat, or ``--dry-run``), ``2`` refusal/usage, ``4`` manifest error,
otherwise the child's own code.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from solvefs import ManifestError, SolveRecorder, verify_manifest  # noqa: E402
from solvefs import recorder as recorder_mod  # noqa: E402
from solvefs.schema import FAMILIES  # noqa: E402

#: Seconds between "[alive] ..." heartbeats while the child says nothing.
HEARTBEAT_INTERVAL = 10.0
#: Seconds between "[progress] ..." lines, however chatty the child is.
PROGRESS_INTERVAL = 10.0
#: Exit code for a refusal (no git, bad spec, no command).
REFUSAL_EXIT = 2
#: Exit code for a manifest that could not be written or validated.
MANIFEST_ERROR_EXIT = 4

REQUIRED_SPEC_KEYS = ("slug", "family", "question", "gate", "on_pass", "on_fail")
NUMBER_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def two_sided(block: dict[str, Any] | None) -> bool:
    """True when a ``verdict`` block is the two-sided ``target``/``tol`` form."""
    return bool(block) and ("target" in block or "tol" in block)


class SpecError(ValueError):
    """The ``--spec`` document cannot be turned into a recording."""


class ChildFailed(RuntimeError):
    """The child ran and exited non-zero; the manifest is marked failed."""


# --------------------------------------------------------------------------- #
# spec handling
# --------------------------------------------------------------------------- #


def load_spec(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SpecError(f"cannot read spec {path}: {exc}") from exc
    try:
        spec = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SpecError(f"spec {path} is not valid JSON: {exc}") from exc
    if not isinstance(spec, dict):
        raise SpecError(f"spec {path} must be a JSON object, not {type(spec).__name__}")
    return spec


def check_spec(spec: dict[str, Any], path: Path) -> None:
    missing = [key for key in REQUIRED_SPEC_KEYS if key not in spec]
    if missing:
        raise SpecError(f"spec {path} is missing required key(s): {', '.join(missing)}")
    # The family vocabulary is closed and SolveRecorder refuses an unknown one at
    # construction -- i.e. after the plan looked fine. Validate it here, in the
    # planning path, so a typo is a plan-time refusal and never a launch-time
    # surprise.
    if spec["family"] not in FAMILIES:
        raise SpecError(
            f"spec {path}: 'family' {spec['family']!r} not in the closed family "
            f"vocabulary {', '.join(FAMILIES)}"
        )
    for key in ("verdict", "progress"):
        block = spec.get(key)
        if block is None:
            continue
        if not isinstance(block, dict) or not isinstance(block.get("regex"), str):
            raise SpecError(f"spec {path}: '{key}' must be an object with a string 'regex'")
        try:
            re.compile(block["regex"])
        except re.error as exc:
            raise SpecError(f"spec {path}: '{key}.regex' does not compile: {exc}") from exc
    verdict = spec.get("verdict")
    if verdict is not None:
        has_target_form = "target" in verdict or "tol" in verdict
        has_threshold_form = "threshold" in verdict
        if has_target_form and has_threshold_form:
            raise SpecError(
                f"spec {path}: 'verdict' supplies BOTH forms -- 'threshold' "
                "(one-sided) and 'target'+'tol' (two-sided); keep exactly one"
            )
        if has_target_form:
            for key in ("target", "tol"):
                if key not in verdict:
                    raise SpecError(
                        f"spec {path}: 'verdict.{key}' is required in the "
                        "two-sided 'target'+'tol' form"
                    )
                if not _is_number(verdict[key]):
                    raise SpecError(f"spec {path}: 'verdict.{key}' must be a number")
            if float(verdict["tol"]) <= 0:
                raise SpecError(f"spec {path}: 'verdict.tol' must be > 0")
            if "direction" in verdict:
                raise SpecError(
                    f"spec {path}: 'verdict.direction' must be absent in the "
                    "two-sided 'target'+'tol' form (being low OR high is a "
                    "failure, so a direction would be noise); drop it or use "
                    "the one-sided form"
                )
        elif has_threshold_form:
            if not _is_number(verdict["threshold"]):
                raise SpecError(f"spec {path}: 'verdict.threshold' must be a number")
            if verdict.get("direction", "below") not in ("below", "above"):
                raise SpecError(
                    f"spec {path}: 'verdict.direction' must be 'below' or 'above'"
                )
        else:
            raise SpecError(
                f"spec {path}: 'verdict' must supply either 'threshold' "
                "(one-sided) or 'target'+'tol' (two-sided)"
            )
    outputs = spec.get("outputs") or []
    if not isinstance(outputs, list) or not all(isinstance(p, str) for p in outputs):
        raise SpecError(f"spec {path}: 'outputs' must be a list of glob strings")


def predicted_solve_id(family: str, slug: str) -> str:
    """The id ``SolveRecorder`` will mint, computed without touching the disk."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{family}-{slug}"


def describe_gate(gate: dict[str, Any]) -> str:
    metric = gate.get("metric")
    kind = gate.get("kind")
    return f"{metric} {kind} target={gate.get('target')!r} tol={gate.get('tol')!r}"


# --------------------------------------------------------------------------- #
# git gate
# --------------------------------------------------------------------------- #


def git_state(root: Path) -> tuple[bool, str]:
    """Return ``(available, reason_when_not)`` for the repository root."""
    if shutil.which("git") is None:
        return False, "git is not on PATH"
    if not (root / ".git").exists():
        return False, f"{root} is not a git worktree (no .git)"
    return True, ""


# --------------------------------------------------------------------------- #
# previous-run detection
# --------------------------------------------------------------------------- #


def previous_runs(
    root: Path, family: str, config: Any, argv: Sequence[str]
) -> list[tuple[Path, dict[str, Any]]]:
    """Manifests under ``solves/`` recorded from the same config and command."""
    found: list[tuple[Path, dict[str, Any]]] = []
    for path in sorted(recorder_mod.solves_dir(root).glob("*/MANIFEST.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("intent", {}).get("family") != family:
            continue
        if data.get("config") != config:
            continue
        if list(data.get("code", {}).get("argv") or []) != list(argv):
            continue
        found.append((path, data))
    return found


def classify_previous(
    previous: Sequence[tuple[Path, dict[str, Any]]],
) -> tuple[str, str, dict[str, Any]] | None:
    """Classify the newest matching run: ``skip``, ``supersede`` or ``rerun``."""
    if not previous:
        return None
    path, data = previous[-1]  # ids are timestamp-prefixed, so the last sorts newest
    solve_id = data.get("solve_id") or path.parent.name
    status = data.get("status")
    if status == "finished":
        return "skip", solve_id, data
    if status == "running":
        return "supersede", solve_id, data
    return "rerun", solve_id, data


def started_at(data: dict[str, Any]) -> str:
    for key in ("created_utc", "started_utc", "gate_declared_utc"):
        if isinstance(data.get(key), str) and data[key]:
            return data[key]
    intent = data.get("intent") or {}
    for key in ("gate_declared_utc", "created_utc"):
        if isinstance(intent.get(key), str) and intent[key]:
            return intent[key]
    return "unknown"


# --------------------------------------------------------------------------- #
# live output plumbing
# --------------------------------------------------------------------------- #


class Heartbeat:
    """Daemon thread printing ``[alive] ...`` while the child stays silent."""

    def __init__(self, started: float) -> None:
        self._started = started
        self._last = started
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._loop, name="recorded-run-heartbeat", daemon=True
        )

    def touch(self) -> None:
        self._last = time.monotonic()

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop.wait(HEARTBEAT_INTERVAL):
            elapsed = time.monotonic() - self._started
            idle = time.monotonic() - self._last
            print(f"[alive] {elapsed:.0f}s  last output {idle:.0f}s ago", flush=True)


class Progress:
    """At most one ``[progress]`` line per ``PROGRESS_INTERVAL`` seconds."""

    def __init__(self, block: dict[str, Any] | None) -> None:
        self._pattern = re.compile(block["regex"]) if block else None
        self._last = 0.0

    def feed(self, line: str, now: float) -> None:
        if self._pattern is None:
            return
        match = self._pattern.search(line)
        if match is None:
            return
        if self._last and now - self._last < PROGRESS_INTERVAL:
            return
        self._last = now
        groups = [value for value in match.groups() if value is not None]
        if (
            len(groups) >= 2
            and NUMBER_RE.match(groups[0])
            and NUMBER_RE.match(groups[1])
            and float(groups[1])
        ):
            done = float(groups[0])
            total = float(groups[1])
            print(f"[progress] {done:g}/{total:g}  {100.0 * done / total:.0f}%", flush=True)
        else:
            shown = (groups[0] if groups else match.group(0)).strip()
            print(f"[progress] {shown}", flush=True)


def run_child(
    command: Sequence[str],
    cwd: Path,
    log_path: Path,
    spec: dict[str, Any],
    hits: list[str],
) -> int:
    """Run the child, relaying output; return its exit status."""
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    env.setdefault("PYTHONIOENCODING", "utf-8")

    verdict_block = spec.get("verdict")
    verdict_pattern = re.compile(verdict_block["regex"]) if verdict_block else None
    progress = Progress(spec.get("progress"))

    started = time.monotonic()
    heartbeat = Heartbeat(started)
    heartbeat.start()
    process = subprocess.Popen(
        list(command),
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    returncode = 1
    try:
        assert process.stdout is not None
        with log_path.open("a", encoding="utf-8", errors="replace") as log:
            for raw in process.stdout:
                heartbeat.touch()
                line = raw if raw.endswith("\n") else raw + "\n"
                sys.stdout.write(line)
                sys.stdout.flush()
                log.write(line)
                log.flush()
                stripped = line.rstrip("\n")
                if verdict_pattern is not None and verdict_pattern.search(stripped):
                    hits.append(stripped)
                progress.feed(stripped, time.monotonic())
        process.stdout.close()
        returncode = process.wait()
    finally:
        heartbeat.stop()
        if process.poll() is None:  # interrupted: do not leave the child behind
            process.kill()
            process.wait()
    print(f"[exit] {returncode} in {time.monotonic() - started:.1f}s", flush=True)
    return returncode


# --------------------------------------------------------------------------- #
# verdict and outputs
# --------------------------------------------------------------------------- #


def evaluate_verdict(
    block: dict[str, Any] | None, hits: Sequence[str]
) -> tuple[bool, float | None, str]:
    """Turn the spec's ``verdict`` block into ``(passed, measured, note)``."""
    if not block:
        return True, None, "no verdict declared; the run is recorded unevaluated"
    pattern = re.compile(block["regex"])
    group = int(block.get("group", 1))
    measured: float | None = None
    for line in hits:
        match = pattern.search(line)
        if match is None:
            continue
        try:
            measured = float(match.group(group))
        except (IndexError, TypeError, ValueError):
            continue
    if measured is None:
        return False, None, f"verdict regex {block['regex']!r} matched no numeric value"
    if two_sided(block):
        # Reproducibility gate: the re-measured value must match the recorded
        # one, so a value below the target fails exactly as a value above does.
        target = float(block["target"])
        tol = float(block["tol"])
        error = abs(measured - target)
        return (
            error <= tol,
            measured,
            f"measured {measured:.12g} abs(err) {error:.1e} <= {tol:.12g} "
            f"tolerance on {target:.12g}",
        )
    direction = block.get("direction", "below")
    threshold = float(block["threshold"])
    comparator = "<=" if direction == "below" else ">="
    passed = measured <= threshold if direction == "below" else measured >= threshold
    return passed, measured, f"measured {measured:.12g} {comparator} {threshold:.12g}"


def expand_outputs(globs: Sequence[str], base: Path) -> list[Path]:
    found: list[Path] = []
    for pattern in globs:
        for path in sorted(base.glob(pattern)):
            if path.is_file():
                found.append(path)
    return found


def relative_to_root(path: Path, root: Path) -> Path:
    try:
        return path.resolve().relative_to(root.resolve())
    except ValueError:
        return path


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recorded_run.py",
        description="Run a command under a solvefs manifest (see the module docstring).",
    )
    parser.add_argument("--spec", required=True, type=Path, help="JSON spec file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the plan and exit without recording anything",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "when an identical run already finished, record an independent "
            "repeat instead of skipping it"
        ),
    )
    parser.add_argument(
        "--allow-no-git",
        action="store_true",
        help="record without git provenance (reconstructed grade, NO_GIT_STATE)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="directory the output globs are resolved against (default: repo root)",
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="the child command, after a literal --",
    )
    return parser


def refuse(message: str) -> int:
    print(f"[refuse] {message}", file=sys.stderr, flush=True)
    return REFUSAL_EXIT


def dry_run_plan(
    spec: dict[str, Any],
    spec_path: Path,
    command: Sequence[str],
    root: Path,
    base: Path,
    git_ok: bool,
    git_reason: str,
    previous: tuple[str, str, dict[str, Any]] | None,
    force: bool = False,
) -> int:
    solve_id = predicted_solve_id(spec["family"], spec["slug"])
    print(f"[dry-run] spec      {spec_path}")
    print(f"[dry-run] solve_id  {solve_id}")
    print(f"[dry-run] root      {root}")
    print(f"[dry-run] family    {spec['family']}  slug {spec['slug']}")
    print(f"[dry-run] argv      {list(command)}")
    print(f"[dry-run] gate      {describe_gate(spec['gate'])}")
    if git_ok:
        print("[dry-run] git       worktree present, git on PATH")
    else:
        print(f"[dry-run] git       unavailable: {git_reason}")
    for pattern in spec.get("outputs") or []:
        count = len(expand_outputs([pattern], base))
        print(f"[dry-run] outputs   {pattern} -> {count} match(es) under {base}")
    verdict = spec.get("verdict")
    if verdict:
        if two_sided(verdict):
            print(
                "[dry-run] verdict   "
                f"/{verdict['regex']}/ group {verdict.get('group', 1)} "
                f"two-sided |measured - {float(verdict['target']):g}| <= "
                f"{float(verdict['tol']):g} (a value BELOW the target fails "
                "exactly as one above it does)"
            )
        else:
            print(
                "[dry-run] verdict   "
                f"/{verdict['regex']}/ group {verdict.get('group', 1)} "
                f"{verdict.get('direction', 'below')} {verdict['threshold']}"
            )
    progress = spec.get("progress")
    if progress:
        print(f"[dry-run] progress  /{progress['regex']}/")
    if previous is None:
        print("[dry-run] action    would record a new manifest")
    else:
        action, solve_id, _ = previous
        if action == "skip" and force:
            print(
                "[dry-run] action    would record an independent repeat of "
                f"{solve_id}"
            )
        else:
            print(f"[dry-run] action    {action}: {solve_id}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    command = [item for item in args.command]
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        return refuse("no command given; pass it after a literal --, e.g. `-- python run.py`")

    try:
        root = Path(recorder_mod.repo_root())
        spec = load_spec(args.spec)
        check_spec(spec, args.spec)
    except SpecError as exc:
        return refuse(str(exc))

    base = Path(args.out_dir) if args.out_dir is not None else root
    # The recorder normalises a missing config to {}, so matching must too.
    config = spec.get("config") or {}
    git_ok, git_reason = git_state(root)
    previous = classify_previous(previous_runs(root, spec["family"], config, command))

    if args.dry_run:
        return dry_run_plan(
            spec, args.spec, command, root, base, git_ok, git_reason, previous, args.force
        )

    if not git_ok and not args.allow_no_git:
        return refuse(
            f"cannot record a manifest: {git_reason}. "
            "A manifest is a provenance record, so a run without git HEAD/dirty "
            "state cannot be traced back to the tree that produced it; "
            "initialise a worktree or pass --allow-no-git to record a "
            "reconstructed-grade run that verify will flag as NO_GIT_STATE."
        )

    supersedes: str | None = None
    if previous is not None:
        action, previous_id, data = previous
        if action == "skip":
            if not args.force:
                print(f"[skip] already recorded: {previous_id}", flush=True)
                return 0
            # A repeat is a new execution, not a replacement: no supersedes,
            # and the older record is left untouched.
            print(
                f"[repeat] {previous_id} finished "
                f"{data.get('finished_utc') or 'unknown'}; "
                "recording an independent repeat",
                flush=True,
            )
        if action == "supersede":
            print(
                f"[supersede] {previous_id} (running since {started_at(data)})",
                flush=True,
            )
            supersedes = previous_id
        else:
            print(
                f"[rerun] {previous_id} ended '{data.get('status')}'; recording again",
                flush=True,
            )

    if not git_ok:
        print(
            "[NO_GIT_STATE] recording without git provenance: this run is "
            f"reconstructed-grade ({git_reason}); verify will flag NO_GIT_STATE",
            flush=True,
        )

    recorder = SolveRecorder(
        family=spec["family"],
        question=spec["question"],
        gate=spec["gate"],
        on_pass=spec["on_pass"],
        on_fail=spec["on_fail"],
        entrypoint=spec.get("entrypoint") or command[0],
        config=config,
        argv=list(command),
        slug=spec["slug"],
        modules=spec.get("modules") or [],
        root=root,
    )
    run_dir = Path(recorder_mod.solves_dir(root)) / recorder.solve_id
    run_dir.mkdir(parents=True, exist_ok=True)
    log_path = run_dir / "run.log"

    hits: list[str] = []
    child_code = 0
    try:
        with recorder:
            if supersedes is not None:
                recorder.manifest["supersedes"] = [supersedes]
            print(f"[run] {recorder.solve_id}", flush=True)
            print(f"[cmd] {' '.join(command)}", flush=True)
            child_code = run_child(command, root, log_path, spec, hits)
            if child_code != 0:
                raise ChildFailed(f"command exited {child_code}")
            passed, measured, note = evaluate_verdict(spec.get("verdict"), hits)
            if spec.get("verdict"):
                recorder.set_verdict(passed=passed, measured=measured, note=note)
                print(f"[verdict] {'PASS' if passed else 'FAIL'} {note}", flush=True)
            # The run log is the primary evidence: hash it even when the spec
            # declares no outputs and even when the verdict regex matched
            # nothing, so the manifest can prove what the solver printed.
            run_log = relative_to_root(log_path, root)
            recorder.add_output(run_log)
            print(f"[output] {run_log}", flush=True)
            for path in expand_outputs(spec.get("outputs") or [], base):
                recorded = relative_to_root(path, root)
                recorder.add_output(recorded)
                print(f"[output] {recorded}", flush=True)
    except ChildFailed as exc:
        print(f"[fail] {exc}", flush=True)
        return child_code or 1
    except ManifestError as exc:
        print(f"[error] manifest: {exc}", file=sys.stderr, flush=True)
        return MANIFEST_ERROR_EXIT
    except KeyboardInterrupt:
        print("[fail] interrupted", file=sys.stderr, flush=True)
        return 130

    print(f"[recorded] {recorder.solve_id}", flush=True)
    try:
        report = verify_manifest(Path(recorder_mod.manifest_path(recorder.solve_id, root)))
    except Exception as exc:  # verification is a courtesy, never the run's outcome
        print(f"[verify] skipped: {exc}", flush=True)
    else:
        warnings = report.get("warnings") or []
        problems = report.get("problems") or []
        codes = ", ".join(item.split(":", 1)[0].strip() for item in warnings + problems)
        print(
            f"[verify] {len(problems)} error(s), {len(warnings)} warning(s)"
            + (f": {codes}" if codes else ""),
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
