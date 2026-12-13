"""The timing summary's per-phase block: no mean is labelled 'over ALL ticks'.

WHY THIS FILE EXISTS. ``_timing_mean`` DROPS ``None`` values, so its denominator
is the ticks that RECORDED a key, not every tick. For the dense phases (sheet,
build, layer, paint, render, push, other, gap) those two counts coincide, and a
header claiming "ALL ticks" was true by accident; ``screenshot_ms`` is only
recorded on a tick that was granted a screenshot, so the same header said "over
ALL ticks" about ~60 ticks out of 6072 - a claim the code cannot support.

What is pinned here:

* a key recorded on EVERY row prints exactly the line it printed before, with no
  ``(n=...)`` suffix - the fix costs the dense rows nothing;
* a key recorded on SOME rows states the count it was really averaged over, and
  the figure is the mean of those rows (not of all of them);
* the header no longer contains the words ``ALL ticks``.

The REAL printer runs: ``_timing_write_summary`` writes its file into a tmp path
and the test reads it back, so nothing here reimplements its formatting.
"""

from __future__ import annotations

import poc_app as app

# The phases the block prints, in the order it prints them.
_DENSE_KEYS = (
    "sheet_ms",
    "layer_ms",
    "paint_ms",
    "render_ms",
    "push_ms",
    "other_ms",
    "gap_ms",
)


def _rows(count, screenshots=None):
    """``count`` tick rows; a screenshot is recorded ONLY where ``screenshots`` says.

    ``screenshots`` maps a row index to its ``screenshot_ms``, so a sparse key is
    sparse for the same reason it is in a real run: the shot was rationed away on
    every other tick.
    """
    screenshots = dict(screenshots or {})
    rows = []
    for index in range(count):
        row = {
            "tick": index,
            "index": index,
            "layer": "PAINT",
            "total_ms": 10.0,
            "sheet_ms": 12.5,
            "build_ms": None,
            "layer_ms": 1.0,
            "paint_ms": 2.0,
            "render_ms": 3.0,
            "push_ms": 4.0,
            "other_ms": 0.5,
            "gap_ms": 1.5,
        }
        if index in screenshots:
            row["screenshot_ms"] = screenshots[index]
        rows.append(row)
    return rows


def _summary_lines(monkeypatch, tmp_path, rows, shot_count=0):
    """Run the REAL printer over ``rows`` and return the summary's lines."""
    path = tmp_path / "timing" / "poc_timing_summary.txt"
    monkeypatch.setattr(app, "_TIMING_SUMMARY_PATH", path)
    monkeypatch.setattr(app, "_TIMING_ENABLED", True)
    monkeypatch.setitem(app._TIMING, "rows", rows)
    monkeypatch.setitem(app._TIMING, "shot_count", shot_count)
    app._timing_write_summary()
    assert path.exists(), "the printer wrote no summary file"
    return path.read_text(encoding="utf-8").splitlines()


def _block(lines):
    """``(header, {key: line})`` for the per-phase block.

    The block is the header plus the run of INDENTED lines under it; the next
    header ("mean of the rebuild phase ...") is not indented, which is what ends
    the run - ``build_ms`` appears in both blocks, so the boundaries matter.
    """
    for position, line in enumerate(lines):
        if line.startswith("mean of each phase"):
            block = {}
            for follow in lines[position + 1:]:
                if not follow.startswith("  "):
                    break
                block[follow[2:17].strip()] = follow
            return line, block
    raise AssertionError(f"no per-phase header in the summary: {lines!r}")


def test_a_key_recorded_on_every_tick_keeps_its_exact_old_line(monkeypatch, tmp_path):
    """The dense rows must be BYTE-IDENTICAL: a suffix there would be noise."""
    header, block = _block(_summary_lines(monkeypatch, tmp_path, _rows(4)))
    assert header == "mean of each phase over the ticks that recorded it (ms):"

    assert block["sheet_ms"] == f"  {'sheet_ms':<15}{app._timing_num(12.5)}", (
        f"the dense row changed shape: {block['sheet_ms']!r}"
    )
    for key in _DENSE_KEYS:
        assert "(n=" not in block[key], (
            f"{key} is recorded on every tick, so it needs no count: {block[key]!r}"
        )


def test_a_sparse_key_says_how_many_ticks_it_was_averaged_over(monkeypatch, tmp_path):
    """The operator's case: 2 screenshots among 6 ticks, labelled with the real n."""
    rows = _rows(6, screenshots={1: 10.0, 4: 20.0})
    _, block = _block(_summary_lines(monkeypatch, tmp_path, rows, shot_count=2))
    line = block["screenshot_ms"]
    assert line == (
        f"  {'screenshot_ms':<15}{app._timing_num(15.0)}  (n=2 of 6)"
    ), (
        f"the screenshot mean does not carry its own denominator: {line!r} - and "
        "it must be the mean of the TWO recorded ticks (15.000), not of all six"
    )
    # A key recorded on NO tick says so rather than inventing a denominator.
    assert block["build_ms"].endswith("(n=0 of 6)"), block["build_ms"]


def test_the_header_no_longer_claims_all_ticks(monkeypatch, tmp_path):
    """The old header was a claim the code could not support for a sparse key."""
    rows = _rows(3, screenshots={0: 19.283})
    lines = _summary_lines(monkeypatch, tmp_path, rows, shot_count=1)
    header, block = _block(lines)
    assert "ALL ticks" not in header, header
    assert header == "mean of each phase over the ticks that recorded it (ms):"
    assert not any("ALL ticks" in line for line in lines), (
        "a line still claims a mean over ALL ticks"
    )
    assert block["screenshot_ms"].endswith("(n=1 of 3)"), block["screenshot_ms"]
