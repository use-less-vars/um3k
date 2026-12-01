#!/usr/bin/env bash
# =============================================================================
# tools/host/pml-validation/run.sh
#
# Stage 0 of docs/design/pml_validation_proposal.md: close EVERY face of the
# production microstrip box (PEC, no PML) and check that the reflection
# coefficient the harness recovers is |Gamma| = 1 at phase +-180 deg.  The
# closed box has an exact answer, so this run is a sign / normalisation check on
# the whole chain (solver -> plane dump -> rebuilt port voltage -> two-wave
# fit), not a measurement of travelling-wave behaviour.
#
# This driver is deliberately thin: it finds the repository root, cds there,
# resolves an interpreter that can actually import emfit (the compiled kernel
# lives in the project venv, not in the default python3), and hands over to
# run_s0_pecbox.py with every argument forwarded verbatim.
#
# COST: --selftest and --load are a few seconds.  The default Stage-0 solve is
# 440x60x33 = 871200 cells x 3750 steps = 3.267e9 cell-steps, and it is MEASURED
# at 140.9 s on the host = 2.32e7 cell-steps/s (audit off, no checkpoints).
# The earlier "~31 min" figure came from the 1.744e6 cell-steps/s constant
# (1873.8 s for the same 3.267e9 cell-steps): that constant describes the
# audit-on / checkpoint-on PYTHON path, not the compiled-kernel path this
# driver takes, so it is 13.3x too slow here.  --ringdown costs the same ~140 s
# (same box, same 3750 steps, plane dump off).
#
# OUTPUTS, all REPO-ROOT relative (tools/host/*/*/out/ is gitignored):
#   out/stage0_result.json   the solve's result, verdicts and layer record
#   out/planes_stage0.npz    the station-plane dump it was fitted from
#   --out / --planes override them and are resolved against the root as well,
#   so ./run.sh behaves identically from any working directory.
#
# EXIT STATUS: 0 = every gate passed; 1 = the run finished and a gate FAILED
# (a verdict, not a harness error -- a non-closed dump is expected to exit 1);
# 2 = no repository root found; 12 = no interpreter could import emfit.
# =============================================================================
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- repository root -------------------------------------------------------
# NEVER count ".." levels: this file sits THREE below the root, and a fixed
# count yields <repo>/tools -- which is how `import emfit` dies on a moved copy.
REPO="$(git -C "$HERE" rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "${REPO:-}" ] || [ ! -d "$REPO/emfit" ]; then
    REPO="$HERE"
    while [ ! -d "$REPO/emfit" ]; do
        if [ "$REPO" = "/" ]; then
            echo "FATAL: cannot find the repository root." >&2
            echo "       started at : $HERE" >&2
            echo "       walked up  : to / without finding it" >&2
            echo "       looked for : <dir>/emfit (an emfit/ package directory)" >&2
            exit 2
        fi
        REPO="$(dirname "$REPO")"
    done
fi
cd "$REPO" || exit 2
export C1_REPO="$REPO"
export REPO

# --- import path, built the way the production launcher builds it ----------
# emfit.evolve refuses the Python fallback while an unimportable emfit_core .so
# sits on disk, so the venv's site-packages and build/cpp are what make the
# kernel importable rather than optional.  Prepended only when missing.
for _PP in "$REPO/.venv/lib/python3.12/site-packages" "$REPO/build/cpp"; do
    [ -d "$_PP" ] || continue
    case ":${PYTHONPATH:-}:" in
        *":$_PP:"*) : ;;
        *) PYTHONPATH="$_PP${PYTHONPATH:+:$PYTHONPATH}" ;;
    esac
done
PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH

# --- does this invocation need the compiled kernel? ------------------------
# --selftest and --load only reach plane_voltage (numpy + emfit.ports).
NEED_KERNEL=1
for _ARG in "$@"; do
    case "$_ARG" in
        --selftest|--load|--load=*|--help|-h) NEED_KERNEL=0 ;;
    esac
done

# --- interpreter: the venv first (that is where the kernel lives) ----------
PY=""
for cand in ${PYTHON:-} "$REPO/.venv/bin/python3" "python3"; do
    [ -n "$cand" ] || continue
    if ! command -v "$cand" >/dev/null 2>&1; then
        echo "   skip  $cand  (not executable)"
        continue
    fi
    if ! "$cand" -c 'import numpy' >/dev/null 2>&1; then
        echo "   skip  $cand  (no numpy)"
        continue
    fi
    if ! "$cand" -c 'import emfit.ports' >/dev/null 2>&1; then
        echo "   skip  $cand  (cannot import emfit.ports)"
        continue
    fi
    PY="$cand"
    echo "   choose $cand"
    break
done
if [ -z "$PY" ]; then
    echo "FAIL(preflight): no interpreter imports numpy + emfit.ports (repo $REPO)" >&2
    exit 12
fi

KERNEL=""
if "$PY" -c 'import emfit.studies' >/dev/null 2>&1; then KERNEL="yes"; fi

echo "repo        : $REPO"
echo "interpreter : $PY ($("$PY" -V 2>&1))"
echo "pythonpath  : $PYTHONPATH"
echo "kernel      : ${KERNEL:-NOT importable}"
echo "argv        : $*"
if [ "$NEED_KERNEL" -eq 1 ] && [ -z "$KERNEL" ]; then
    echo "FAIL(preflight): this is a SOLVE and $PY cannot import emfit.studies" >&2
    echo "  the compiled kernel is not on the PYTHONPATH printed above;" >&2
    echo "  build it, or run the Python reference deliberately with:" >&2
    echo "    EMFIT_FORCE_PYTHON=1 $0 $*" >&2
    exit 12
fi
echo "------------------------------------------------------------------------"

# Keep the *python* exit status (0 pass / 1 gate FAIL) and still print a DONE
# line, so a crashed run is visible rather than a silent truncation.
"$PY" -u "$HERE/run_s0_pecbox.py" "$@"
STATUS=$?
echo "DONE run.sh elapsed=${SECONDS}s exit=${STATUS}"
exit "$STATUS"
