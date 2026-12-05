#!/usr/bin/env python3
"""Patch experiments/c12_nonlinear.py: add the C12_NL_SCALE diagnostic knob.

Two edits, each asserted to occur exactly once, whole-file rewrite at the end:

1. ``_env_float`` next to ``_env_int`` / ``_env_flag``.
2. ``C12_NL_SCALE`` in ``main``: multiply the CHOLESKY FACTOR of the DECLARED odd block by
   the scale before it draws the beta error.  The declared covariance itself -- and so
   everything the estimator is told -- is untouched.  A scale != 1 draw is a different
   distribution and may not be mixed into the scale-1 state, so the run refuses to reuse
   the default state path.

Idempotent: refuses if the knob is already present.
"""

import pathlib
import sys

TARGET = pathlib.Path(__file__).with_name("c12_nonlinear.py")

ENV_HELPER_OLD = '''def _env_flag(name, default):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return bool(default)
    return raw.strip().lower() not in ("0", "false", "no", "off", "")
'''

ENV_HELPER_NEW = ENV_HELPER_OLD + '''

def _env_float(name, default):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return float(default)
    return float(raw.strip())
'''

SCALE_OLD = '''         + (f"  (jitter {jitter:.3e})" if jitter else ""))
'''

SCALE_NEW = SCALE_OLD + '''
    # DIAGNOSTIC KNOB: scales the DRAWN beta error only.  The declared cov_product_G, and
    # therefore everything the estimator is told and everything this file prints about the
    # DECLARED covariance, is untouched.  A run at scale != 1 is a different distribution
    # and must not be mixed into the scale-1 state, so it refuses to reuse that path.
    scale = _env_float("C12_NL_SCALE", 1.0)
    if scale != 1.0:
        if not os.environ.get("C12_NL_STATE"):
            raise SystemExit(
                f"REFUSED: C12_NL_SCALE = {scale:g} draws from a scaled supplier "
                f"distribution, so its trials cannot be mixed with the scale-1 draws in "
                f"{state_path}. Set C12_NL_STATE to a separate path."
            )
        chol = chol * scale
    _say(f"SCALE                  {scale:g}  (the DRAWN beta error is multiplied by this; "
         "the DECLARED covariance is untouched -- diagnostic knob, not a regime)")
'''


def main():
    text = TARGET.read_text(encoding="utf-8")
    if "C12_NL_SCALE" in text:
        print(f"REFUSED: {TARGET} already carries C12_NL_SCALE")
        return 1
    for name, old, new in (
        ("_env_float helper", ENV_HELPER_OLD, ENV_HELPER_NEW),
        ("C12_NL_SCALE in main", SCALE_OLD, SCALE_NEW),
    ):
        count = text.count(old)
        assert count == 1, f"{name}: expected exactly 1 occurrence, found {count}"
        text = text.replace(old, new, 1)
        print(f"PATCHED {name}")
    TARGET.write_text(text, encoding="utf-8")
    print(f"WROTE   {TARGET}  {len(text)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
