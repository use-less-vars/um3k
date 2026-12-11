"""SEMANTIC REGENERATION test for the C12 coverage artefact -- NOT the identity pin.

Two contracts are kept apart, as the TE ruling of 2026-12-11 requires:

* ARTEFACT IDENTITY -- the committed canonical file has the reviewed SHA256.  That contract is
  tested in ``tests/test_c12_nearnull_tolerance.py`` (arm 9 pins the canonical digest), NOT here.
  No digest is read as evidence of content anywhere in this file.
* SEMANTIC REGENERATION -- a fresh scratch execution reproduces the canonical scientific payload
  under a declared, versioned normalisation contract.  That is what this file tests.

Authority: ``docs/design/te_ruling_2026_12_11_c12_semantic_reproducibility.md`` (TE ruling,
2026-12-11, ACCEPT WITH CONDITIONS; sections 3 and 4 are the parts implemented here).  The contract
maintained here is written up in ``docs/design/c12_semantic_reproducibility_contract.md``; that note
and this file are the two halves of the semantic regeneration responsibility.

BOUNDED CLAIM.  A match here establishes semantic agreement between the installed record and one
fresh execution at the current revision, under the normalisation rules declared below.  It does NOT
establish universal bitwise determinism, and it says nothing about other machines, runtimes or
future executions.  It is an assurance result, never a physics result: the C12 near-null gate
remains OPEN and no verdict is asserted anywhere in this file.

NOT EVIDENCE: the fresh run's byte digest and its file size are NOT used as evidence of anything.
Two runs of the same emitter differ in digest because ``wall_time_s`` sits inside the hashed bytes,
and equal sizes are equally uninformative -- a fresh run and the record can agree in size while
differing in content.  Comparison is at leaf granularity, by exact equality, with no tolerance.

The flattener below is INDEPENDENT of the one in ``tests/test_c12_nearnull_tolerance.py`` on purpose:
a bug in one must not blind the other.  It also walks LIST ELEMENTS, which that helper does not, so
structural drift inside a list is caught rather than skipped.
"""

import hashlib
import json
import pathlib
import subprocess
import sys
from dataclasses import dataclass

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_JSON = REPO_ROOT / "artifacts" / "c12_governed" / "coverage.json"
DRIVER = REPO_ROOT / "experiments" / "c12_governed_coverage.py"

# ----------------------------------------------------------------------
# the declared normalisation contract (v1) -- narrow, versioned, justified
# ----------------------------------------------------------------------
NORMALISATION_CONTRACT_VERSION = 1

#: The ONLY leaves excluded from semantic comparison.  Widening this set is a contract change: it
#: requires a version bump, a justification entry below, and a review.
NORMALISED_LEAVES = frozenset({("wall_time_s",)})

#: Why each declared-normalised leaf may be normalised.  Every member of NORMALISED_LEAVES must
#: have an entry here, and no key may sit outside NORMALISED_LEAVES.
NORMALISATION_JUSTIFICATION = {
    ("wall_time_s",): (
        "It is the wall-clock duration of the run, it sits inside the hashed bytes only because the"
        " record embeds its own timing, and it carries no scientific content."
    ),
}


def _sort_key(path):
    """Deterministic total order over leaf paths, whose parts are strings or list indices."""
    return tuple((0, part) if isinstance(part, int) else (1, part) for part in path)


def _render_path(path):
    return ".".join(str(part) for part in path)


def flatten(node, prefix=()):
    """Flatten a payload to ``{leaf path tuple: leaf}``, walking dicts AND list elements.

    List components of a path are integer indices, the finer of the two local conventions, so that
    an element added to, removed from or changed inside a list is visible as its own leaf.  Dict-key
    ordering is irrelevant because the result is keyed by path tuple.
    """
    if isinstance(node, dict):
        if not node:
            return {prefix: {}}
        flat = {}
        for key, value in node.items():
            flat.update(flatten(value, prefix + (key,)))
        return flat
    if isinstance(node, list):
        if not node:
            return {prefix: []}
        flat = {}
        for index, value in enumerate(node):
            flat.update(flatten(value, prefix + (index,)))
        return flat
    return {prefix: node}


@dataclass
class ComparisonReport:
    """Outcome of one semantic comparison.  A diff is REPORTED, never raised.

    ``normalised`` holds declared-volatile leaves that differ; ``added``/``removed``/``changed``
    hold every unclassified difference.  The caller decides what a difference means; the
    regeneration test fails closed on any of ``added``, ``removed`` or ``changed``.
    """

    normalised: list
    added: list
    removed: list
    changed: list

    @property
    def differs(self):
        """True if anything unclassified differs -- i.e. if the comparison fails closed."""
        return bool(self.added or self.removed or self.changed)

    def render(self):
        """Human-readable report naming every leaf that was normalised and every one that differed."""

        def block(label, paths):
            if not paths:
                return f"  {label}: 0"
            lines = [f"  {label}: {len(paths)}"]
            lines.extend(f"    {_render_path(path)}" for path in paths)
            return "\n".join(lines)

        lines = [
            f"SEMANTIC REGENERATION REPORT (normalisation contract v{NORMALISATION_CONTRACT_VERSION})",
            block("normalised (declared volatile, excluded from the diff)", self.normalised),
            block("added (present only in the fresh payload)", self.added),
            block("removed (present only in the canonical record)", self.removed),
            block("changed (differing and NOT declared normalised)", self.changed),
        ]
        if self.differs:
            lines.append("RESULT: MISMATCH -- an unclassified difference fails the comparison")
        else:
            lines.append("RESULT: MATCH -- no unclassified difference")
        return "\n".join(lines)


def compare_payloads(canonical, fresh):
    """Compare two payloads leaf by leaf under the declared contract.  Returns a report."""
    canonical_leaves = flatten(canonical)
    fresh_leaves = flatten(fresh)
    added = sorted(
        (path for path in fresh_leaves if path not in canonical_leaves), key=_sort_key
    )
    removed = sorted(
        (path for path in canonical_leaves if path not in fresh_leaves), key=_sort_key
    )
    normalised = []
    changed = []
    for path in sorted(
        (path for path in canonical_leaves if path in fresh_leaves), key=_sort_key
    ):
        if canonical_leaves[path] == fresh_leaves[path]:
            continue
        if path in NORMALISED_LEAVES:
            normalised.append(path)
        else:
            changed.append(path)
    return ComparisonReport(
        normalised=normalised, added=added, removed=removed, changed=changed
    )


def _sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ----------------------------------------------------------------------
# the regeneration arm -- the one that runs the driver
# ----------------------------------------------------------------------
def test_semantic_regeneration_matches_the_canonical_record(tmp_path):
    """A fresh scratch run reproduces the canonical payload under normalisation contract v1.

    The canonical artefact is read, never written: its size and digest are re-checked after the
    run, so this arm can never be the thing that quietly rewrites the record.  No claim is made
    about the fresh file's digest or size -- neither is evidence of anything.
    """
    if not CANONICAL_JSON.is_file():
        pytest.skip(f"canonical record absent: {CANONICAL_JSON.relative_to(REPO_ROOT)}")
    if not DRIVER.is_file():
        pytest.skip(f"driver absent: {DRIVER.relative_to(REPO_ROOT)}")

    size_before = CANONICAL_JSON.stat().st_size
    digest_before = _sha256_of(CANONICAL_JSON)

    fresh_path = tmp_path / "fresh_coverage.json"
    cmd = [
        sys.executable,
        str(DRIVER.relative_to(REPO_ROOT)),
        "--output",
        str(fresh_path),
    ]
    completed = subprocess.run(
        cmd, cwd=REPO_ROOT, capture_output=True, text=True, check=False, timeout=180
    )
    assert completed.returncode == 0, (
        f"driver exited {completed.returncode}\nSTDERR:\n{completed.stderr}\n"
        f"STDOUT (tail):\n{completed.stdout[-2000:]}"
    )
    assert fresh_path.is_file(), f"driver wrote no output at {fresh_path}"

    canonical = json.loads(CANONICAL_JSON.read_text(encoding="utf-8"))
    fresh = json.loads(fresh_path.read_text(encoding="utf-8"))

    # The contract must still describe these payloads: if the volatile leaf vanished, the declared
    # normalisation is stale and a comparison that silently matched nothing would be a false pass.
    canonical_paths = flatten(canonical)
    fresh_paths = flatten(fresh)
    for declared in NORMALISED_LEAVES:
        assert declared in canonical_paths, (
            f"declared-normalised leaf {_render_path(declared)} absent from the canonical record: "
            "the normalisation contract is stale (fail closed)"
        )
        assert declared in fresh_paths, (
            f"declared-normalised leaf {_render_path(declared)} absent from the fresh payload: "
            "the normalisation contract is stale (fail closed)"
        )

    report = compare_payloads(canonical, fresh)
    rendered = report.render()

    assert report.added == [], (
        f"leaves present only in the fresh payload fail the comparison (fail closed)\n{rendered}"
    )
    assert report.removed == [], (
        f"leaves present only in the canonical record fail the comparison (fail closed)\n{rendered}"
    )
    assert report.changed == [], (
        "leaves that differ and are NOT declared normalised fail the comparison (fail closed)\n"
        f"{rendered}"
    )

    # This arm reads the canonical artefact and must leave it byte-identical.
    assert CANONICAL_JSON.stat().st_size == size_before, (
        f"the canonical artefact changed size during this test: {size_before} -> "
        f"{CANONICAL_JSON.stat().st_size}"
    )
    assert _sha256_of(CANONICAL_JSON) == digest_before, (
        "the canonical artefact's digest changed during this test: "
        f"{digest_before} -> {_sha256_of(CANONICAL_JSON)}"
    )


# ----------------------------------------------------------------------
# unit arms -- they prove the fail-closed discrimination on synthetic payloads, no driver run
# ----------------------------------------------------------------------
def test_unit_identical_payloads_produce_an_empty_report():
    payload = {"a": 1, "b": {"c": [1, 2]}, "wall_time_s": 1.0}
    report = compare_payloads(payload, json.loads(json.dumps(payload)))
    assert (report.added, report.removed, report.changed, report.normalised) == ([], [], [], [])
    assert report.differs is False
    assert "RESULT: MATCH" in report.render()


def test_unit_a_new_leaf_is_reported_as_added():
    canonical = {"a": 1, "b": {"c": 2}}
    fresh = {"a": 1, "b": {"c": 2, "d": 3}}
    report = compare_payloads(canonical, fresh)
    assert report.added == [("b", "d")]
    assert report.removed == []
    assert report.changed == []
    assert report.differs is True
    rendered = report.render()
    assert "b.d" in rendered
    assert "RESULT: MISMATCH" in rendered


def test_unit_a_changed_unclassified_leaf_is_reported_as_changed():
    canonical = {"a": 1, "b": {"c": 2}}
    fresh = {"a": 1, "b": {"c": 2.0000000001}}
    report = compare_payloads(canonical, fresh)
    assert report.changed == [("b", "c")]
    assert report.added == []
    assert report.removed == []
    assert report.normalised == []


def test_unit_a_changed_wall_time_is_normalised_and_never_changed():
    canonical = {"a": 1, "wall_time_s": 1.5790336869995372}
    fresh = {"a": 1, "wall_time_s": 9.5}
    report = compare_payloads(canonical, fresh)
    assert report.normalised == [("wall_time_s",)]
    assert report.changed == []
    assert report.added == []
    assert report.removed == []
    assert report.differs is False
    rendered = report.render()
    assert "wall_time_s" in rendered
    assert "normalised (declared volatile, excluded from the diff): 1" in rendered


def test_unit_a_missing_leaf_is_reported_as_removed():
    canonical = {"a": 1, "b": {"c": 2}, "d": 4}
    fresh = {"a": 1, "b": {"c": 2}}
    report = compare_payloads(canonical, fresh)
    assert report.removed == [("d",)]
    assert report.added == []
    assert report.changed == []
    assert report.differs is True
    assert "RESULT: MISMATCH" in report.render()


def test_unit_a_new_list_element_is_walked_by_index():
    canonical = {"axes": [{"name": "x"}, {"name": "y"}]}
    fresh = {"axes": [{"name": "x"}, {"name": "y"}, {"name": "z"}]}
    report = compare_payloads(canonical, fresh)
    assert report.added == [("axes", 2, "name")]
    assert report.removed == []
    assert report.changed == []
    assert report.differs is True
    assert "axes.2.name" in report.render()

    # A change INSIDE a list element is caught too, not skipped as an opaque list.
    changed_report = compare_payloads(canonical, {"axes": [{"name": "x"}, {"name": "Y"}]})
    assert changed_report.changed == [("axes", 1, "name")]
    assert changed_report.added == []
    assert changed_report.removed == []


# ----------------------------------------------------------------------
# the contract itself is pinned -- widening it requires editing these literals
# ----------------------------------------------------------------------
def test_the_normalisation_contract_is_pinned_and_narrow():
    """'No other field without separate justification and review' is enforced mechanically here."""
    assert NORMALISATION_CONTRACT_VERSION == 1
    assert NORMALISED_LEAVES == frozenset({("wall_time_s",)})

    assert set(NORMALISATION_JUSTIFICATION) == set(NORMALISED_LEAVES), (
        "every declared-normalised leaf needs exactly one justification, and no justification may "
        "exist for a leaf outside the contract: "
        f"missing={sorted(set(NORMALISED_LEAVES) - set(NORMALISATION_JUSTIFICATION))}, "
        f"extra={sorted(set(NORMALISATION_JUSTIFICATION) - set(NORMALISED_LEAVES))}"
    )
    for path, justification in NORMALISATION_JUSTIFICATION.items():
        assert isinstance(justification, str) and len(justification.strip()) > 20, (
            f"justification for {_render_path(path)} must be a real sentence, not a placeholder"
        )
