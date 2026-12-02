#!/usr/bin/env bash
# =============================================================================
# tools/host/pml-validation/run_s1.sh
#
# Stage 1 of docs/design/pml_validation_proposal.md: does the PML's measured
# reflection FALL as its target is tightened, at a mesh that never changes?
# This is the operator's single entry point; run_s1_pml.py does the work.
#
# COST: ~17 min total, ~320 s per rung (3.267e9 cell-steps at 2.32e7
# cell-steps/s on the host, no PML to flatten and no checkpoints).  The SMOKE
# rung that runs first is 60 steps cut at 30, so it costs seconds.
#
# CPU: this ladder is capped at HALF the cores by default (6 on a 12-core box)
# and runs the solver at idle priority (nice 19, plus ionice class 3 where the
# host has ionice at all).  The cap is exported as OMP_NUM_THREADS /
# OPENBLAS_NUM_THREADS / MKL_NUM_THREADS / NUMEXPR_NUM_THREADS *before* any
# interpreter starts, because that is the only moment it can still bite:
# emfit/_env.py's own pin runs at `import emfit`, but run_s1_pml.py imports
# numpy first, and numpy loads OpenBLAS as it imports -- so the pin is inert and
# the per-step BLAS ddot inside FITStepper.energy() (see run_s0_pecbox.py's
# energy logger) would otherwise spread over every core of the box.
#   Override with `--threads N` (or EMFIT_THREADS=N).  --threads is consumed
# by this script and never forwarded to run_s1_pml.py.  With neither given, an
# OMP_NUM_THREADS (etc.) that you exported yourself always wins.  --selftest
# and --help are never niced: they are cheap and want to be prompt.
#
# WATCH IT LIVE: the solve prints one "step N/3750 ... U ... [s elapsed]" line
# every 100 steps, and out/s1_<tag>_energy.csv is written and flushed once per
# step -- `tail -f out/s1_t1e-2_energy.csv` is the honest progress bar.  The
# meter is why every python call below is launched with -u.
#
# THIS BOX CANNOT BE SOLVED IN A CONTAINER: 440x60x33 = 871200 cells x 3750
# steps, and the compiled kernel is a host build.  Run it here, on the host.
#
# WHAT IT DOES, WITH NO ARGUMENTS
#   1. SMOKE rung first: --target 1e-4 --tag smoke --smoke --force.  Same real
#      solve path, same frame_callback hook, same plane dump -- 60 steps instead
#      of 3750, so a broken hook or a bad path costs seconds, not 17 minutes.
#      If it fails the script ABORTS here and runs no real rung at all.
#   2. THE LADDER: exactly one `run_s1_pml.py` invocation with no arguments,
#      which is the same thing as "t1e-2, then t1e-4, then t1e-6" (that is the
#      order of TARGETS) -- and it is the ONLY route that also prints the
#      combined rung table and the P1/P2 verdict at the end.  Running the three
#      rungs as three separate --target calls would lose that summary, so the
#      table is NOT duplicated here; the end of the run prints the footer below.
#   3. RESTARTABLE: no --force is passed, and run_s1_pml.py skips a rung whose
#      json already exists.  Re-running after an interruption resumes; pass
#      --force only if you actually mean to redo finished rungs.
#
# WITH ARGUMENTS the arguments are forwarded verbatim to run_s1_pml.py and NO
# smoke rung is run first (run_s1.sh --selftest, run_s1.sh --target 1e-6
# --force, run_s1.sh --help ...).  That is what makes the smoke-first policy
# above an operator convenience rather than a law.
#
# OUTPUTS, all REPO-ROOT relative (tools/host/*/*/out/ is gitignored):
#   out/s1_<tag>_result.json   one rung's result, verdicts, headline, proof
#   out/s1_<tag>_energy.csv    its per-step energy log (written live)
#   out/s1_<tag>_planes.npz    its station-plane dump
#   out/s1_ladder.json         the three-rung summary and the gate verdict
#   out/s1_smoke_result.json   the smoke rung (wiring only, never a result)
#
# EXIT STATUS: 0 = every gate passed; 1 = the run finished and a gate FAILED
# (a verdict, not a harness error); 2 = bad usage, or no repository root
# found; 12 = no
# interpreter could import emfit.studies.  A failed SMOKE rung exits with that
# rung's own non-zero status, after the abort banner.
# =============================================================================
set -uo pipefail

# --- how much of this box may the ladder use? ------------------------------
# THE ONE PLACE THAT CAN SIZE THE RUN.  The thread team is fixed the moment
# numpy loads OpenBLAS, so these exports have to happen before any interpreter
# starts (see the CPU note at the top of this file).  Default: HALF the cores.
_DIE() { echo "FATAL: $*" >&2; exit 2; }

_THREADS_ARG=""
_KEEP=()
while [ "$#" -gt 0 ]; do
    case "$1" in
        --threads)
            [ "$#" -ge 2 ] || _DIE "--threads needs a value (e.g. --threads 3)"
            _THREADS_ARG="$2"
            shift 2
            ;;
        --threads=*)
            _THREADS_ARG="${1#--threads=}"
            shift
            ;;
        *)
            _KEEP+=("$1")
            shift
            ;;
    esac
done
# Everything downstream (kernel detection, the argv banner, "any arguments?")
# must see the filtered list, so replace the positional parameters with it.
set -- ${_KEEP[@]+"${_KEEP[@]}"}

_CORES="$(nproc 2>/dev/null || true)"
case "$_CORES" in ''|*[!0-9]*) _CORES=1 ;; esac
[ "$_CORES" -ge 1 ] || _CORES=1
_THREADS_HALF=$(( (_CORES + 1) / 2 ))
[ "$_THREADS_HALF" -ge 1 ] || _THREADS_HALF=1

# Precedence: --threads N, then EMFIT_THREADS, then half the cores.  A cap that
# is not a positive integer is refused HERE, so 0 or "six" can never reach the
# solver and be silently reinterpreted there.
_EXPLICIT=1
if [ -n "$_THREADS_ARG" ]; then
    _THREADS="$_THREADS_ARG"
    _THREADS_FROM="--threads"
elif [ -n "${EMFIT_THREADS:-}" ]; then
    _THREADS="$EMFIT_THREADS"
    _THREADS_FROM="EMFIT_THREADS"
else
    _THREADS="$_THREADS_HALF"
    _THREADS_FROM="default, half of $_CORES cores"
    _EXPLICIT=0
fi
case "$_THREADS" in
    ''|*[!0-9]*) _DIE "thread cap '$_THREADS' (from $_THREADS_FROM) is not a positive integer" ;;
esac
[ "$_THREADS" -ge 1 ] || _DIE "thread cap '$_THREADS' (from $_THREADS_FROM) must be >= 1"

# An explicit cap overrides even an inherited value; with neither given, what
# the operator exported always wins and we only fill in the blanks.
for _V in OMP_NUM_THREADS MKL_NUM_THREADS OPENBLAS_NUM_THREADS NUMEXPR_NUM_THREADS; do
    eval "_CUR=\${$_V:-}"
    if [ "$_EXPLICIT" -eq 1 ] || [ -z "$_CUR" ]; then
        eval "export $_V=\"\$_THREADS\""
    fi
done
unset _V _CUR
echo "threads     : $_THREADS of $_CORES cores ($_THREADS_FROM)"
echo "thread env  : OMP_NUM_THREADS=$OMP_NUM_THREADS OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS"
echo "              MKL_NUM_THREADS=$MKL_NUM_THREADS NUMEXPR_NUM_THREADS=$NUMEXPR_NUM_THREADS"

# --- idle priority, for the python invocations only -----------------------
# Never for this shell: the banner still prints promptly and --selftest, which
# is cheap, stays responsive.  ionice is optional -- not every host has it, and
# it is absent inside most containers -- so it degrades to nice alone.
_PRIO=""
if command -v ionice >/dev/null 2>&1; then _PRIO="ionice -c3" ; fi
if command -v nice   >/dev/null 2>&1; then _PRIO="${_PRIO:+$_PRIO }nice -n 19" ; fi
echo "priority    : ${_PRIO:-none (no nice/ionice on PATH)}"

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
# --selftest only reaches plane_voltage + the analysis functions (numpy).
NEED_KERNEL=1
for _ARG in "$@"; do
    case "$_ARG" in
        --selftest|--help|-h) NEED_KERNEL=0 ;;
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

# --- operator arguments win: forward them, never smoke first ---------------
if [ "$#" -gt 0 ]; then
    # --selftest / --help stay un-niced; a forwarded real run gets the prefix.
    if [ "$NEED_KERNEL" -eq 1 ]; then
        $_PRIO "$PY" -u "$HERE/run_s1_pml.py" "$@"
    else
        "$PY" -u "$HERE/run_s1_pml.py" "$@"
    fi
    STATUS=$?
    echo "DONE run_s1.sh elapsed=${SECONDS}s exit=${STATUS}"
    exit "$STATUS"
fi

# --- 1. SMOKE first: the full solve path at 60 steps, ~seconds ------------
echo "SMOKE first: the real solve path, 60 steps cut at 30 -- a broken hook"
echo "             or a bad path fails HERE, in seconds, not in 17 minutes."
echo "             (artefacts are tagged 'smoke' and are wiring only)"
$_PRIO "$PY" -u "$HERE/run_s1_pml.py" --target 1e-4 --tag smoke --smoke --force
STATUS=$?
if [ "$STATUS" -ne 0 ]; then
    echo "" >&2
    echo "########################################################################" >&2
    echo "# ABORT: the SMOKE rung FAILED (stage: smoke, 1e-4, 60 steps cut at 30)." >&2
    echo "# exit status ${STATUS}.  NO real rung was started." >&2
    echo "#" >&2
    echo "# The smoke rung walks the whole real path -- layer swap, drive cut," >&2
    echo "# frame_callback / station capture, plane dump, the (c)(i) proof and" >&2
    echo "# the two-wave fit -- so this is a wiring or environment failure, not" >&2
    echo "# a physics result.  Read the last traceback above; the likely places" >&2
    echo "# are an unimportable kernel, a station-grid mismatch, or the capture" >&2
    echo "# not matching the dump (see the assert messages)." >&2
    echo "#" >&2
    echo "# Nothing was measured.  Fix the cause, then re-run $0 with no" >&2
    echo "# arguments.  The three real rungs cost ~17 min and are NOT started" >&2
    echo "# until this passes." >&2
    echo "########################################################################" >&2
    exit "$STATUS"
fi
echo "SMOKE ok -- the solve path, the hook and the dump are intact."
echo "------------------------------------------------------------------------"

# --- 2. the ladder: one no-argument invocation, all three rungs in order ---
# No --force: run_s1_pml.py skips any rung whose json already exists, which is
# what makes this restartable.  The combined rung table, the P1/P2 verdict and
# the reading are printed by that run's own ladder summary -- not duplicated.
echo "LADDER: t1e-2 -> t1e-4 -> t1e-6 at a FIXED mesh, ~320 s per rung."
echo "        no --force: a rung whose json exists is skipped (restartable)."
echo "        live: out/s1_<tag>_energy.csv grows one row per step."
echo "------------------------------------------------------------------------"
$_PRIO "$PY" -u "$HERE/run_s1_pml.py"
STATUS=$?

# --- 3. footer: where the artefacts are (the table is already above) ------
echo "------------------------------------------------------------------------"
echo "artefacts under : $REPO/tools/host/pml-validation/out"
echo "  per rung      : s1_t1e-2_result.json  s1_t1e-2_energy.csv  s1_t1e-2_planes.npz"
echo "                  (same three for t1e-4 and t1e-6)"
echo "  combined      : s1_ladder.json   (rows, gate, p1_improves/p2_stalls)"
echo "  smoke         : s1_smoke_result.json  (wiring only, never a result)"
echo "DONE run_s1.sh elapsed=${SECONDS}s exit=${STATUS}"
exit "$STATUS"
