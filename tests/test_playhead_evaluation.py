"""The viewer evaluates AT THE PLAYHEAD, and the caption says how honestly.

The page draws a sample that may be a stored capture or a blend of two, and the
caption is the only thing that tells the reader which. ``_sample_label`` is that
sentence, and it is a PURE function so the four cases can be held still without
booting a page.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))

import poc_app  # noqa: E402


def test_stored_capture_says_stored_and_no_blend():
    label = poc_app._sample_label("|E|", 6, 6, 0.0, 24, False, False)
    assert label == "STORED: |E| capture 7 of 24 (no blend)", label
    assert label.startswith(poc_app.CLAIM_STORED)
    assert poc_app.CLAIM_COMPOSITE not in label
    # The MIXED page: the |E| cuts sit on a stored capture while the |Ez|
    # plane stack blends, so the sentence says BOTH and still claims nothing
    # but STORED for the |E| layer.
    mixed = poc_app._sample_label("|E|", 6, 6, 0.0, 24, False, True)
    assert mixed == (
        "STORED: |E| capture 7 of 24 (no blend); the |Ez| plane stack is "
        "blended between stored captures"
    ), mixed
    assert mixed.startswith(poc_app.CLAIM_STORED)
    assert poc_app.CLAIM_COMPOSITE not in mixed


def test_composite_says_composite_and_names_both_captures():
    label = poc_app._sample_label("|E|", 6, 7, 0.37, 24, False, True)
    assert label == (
        "COMPOSITE: |E| blended between captures 7 and 8 of 24 "
        "(37% toward 8)"
    ), label
    assert label.startswith(poc_app.CLAIM_COMPOSITE)


def test_a_real_blend_never_rounds_down_to_zero_percent():
    label = poc_app._sample_label("|E|", 6, 7, 0.004, 24, False, True)
    assert label.endswith("(<1% toward 8)"), label
    # And a blend about to arrive is not called arrived either.
    near = poc_app._sample_label("|E|", 6, 7, 0.9996, 24, False, True)
    assert near.endswith("(>99% toward 8)"), near


def test_strict_says_the_blend_was_switched_off():
    label = poc_app._sample_label("|E|", 6, 7, 0.37, 24, True, True)
    assert label == "STORED ONLY (blend off): |E| capture 7 of 24", label
    assert poc_app.CLAIM_COMPOSITE not in label


def test_mixed_page_does_not_claim_a_plane_blend_it_did_not_do():
    label = poc_app._sample_label("|E|", 6, 7, 0.37, 24, False, False)
    assert label == (
        "COMPOSITE: |E| blended between captures 7 and 8 of 24 "
        "(37% toward 8); the |Ez| plane stack is stored captures only"
    ), label


def test_no_bracket_falls_back_to_the_plane_stack():
    label = poc_app._sample_label("|E|", None, None, 0.0, 0, False, True)
    assert label == (
        "COMPOSITE: no |E| bracket - the |Ez| plane stack is blended "
        "between stored captures"
    ), label
    plain = poc_app._sample_label("|E|", None, None, 0.0, 0, False, False)
    assert plain == (
        "STORED: no |E| bracket - the |Ez| plane stack shows its stored capture"
    ), plain
