#!/usr/bin/env bash
# tools/host/pulse-reflection/run_pulse.sh -- the operator's ONE entry point:
# smoke both arms -> solve pml -> solve pecref -> analyse.  The banner below
# describes the experiment; this header is what you need before starting it.
#   COST: NO 3200-step pulse run has been measured.  The only basis is
# run_s1.sh's note for the SAME mesh, which disagrees with itself: "3.267e9
# cell-steps at 2.32e7 cell-steps/s" implies ~141 s per 3750-step rung
# (0.038 s/step), its "~320 s per rung" implies 0.085 s/step.  So a RANGE:
# 0.04-0.09 s/step x 3200 x 2 arms = ~4-10 min, plus seconds of smoke.
#   SAFE TO RE-RUN: an existing capture is SKIPPED (resume); FORCE=1 re-runs
# and overwrites it.  Nothing here ever deletes a capture.  DRYRUN=1 prints
# every command and exits 0 unsolved.
#   EXIT: 0 all stages ok and the pair analysed; a failing smoke/solve exits
# with that stage's status; 2 bad usage / no repo root, or the analysis's own 2
# (refused, or the control failed -- then there is NO PML claim); 12 no interp.
#   CPU: half the cores unless --threads N / EMFIT_THREADS=N; solves are niced;
# the thread env is exported BEFORE any interpreter starts.
# =============================================================================
set -uo pipefail
_DIE() { echo "FATAL: $*" >&2; exit 2; }
_THREADS_ARG=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --threads)   [ "$#" -ge 2 ] || _DIE "--threads needs a value (e.g. --threads 3)"
                     _THREADS_ARG="$2"; shift 2 ;;
        --threads=*) _THREADS_ARG="${1#--threads=}"; shift ;;
        -h|--help)   echo "usage: $0 [--threads N]  (DRYRUN=1 plan, FORCE=1 re-run; header above)"; exit 0 ;;
        *) _DIE "unknown argument '$1' -- this script takes --threads N only; other flags belong to run_pulse.py" ;;
    esac
done
_CORES="$(nproc 2>/dev/null || true)"
case "$_CORES" in ''|*[!0-9]*) _CORES=1 ;; esac
[ "$_CORES" -ge 1 ] || _CORES=1
_HALF=$(( (_CORES + 1) / 2 )); [ "$_HALF" -ge 1 ] || _HALF=1
_EXPLICIT=1
if   [ -n "$_THREADS_ARG" ];       then _THREADS="$_THREADS_ARG"; _FROM="--threads"
elif [ -n "${EMFIT_THREADS:-}" ];  then _THREADS="$EMFIT_THREADS"; _FROM="EMFIT_THREADS"
else _THREADS="$_HALF"; _FROM="default, half of $_CORES cores"; _EXPLICIT=0; fi
case "$_THREADS" in ''|*[!0-9]*) _DIE "thread cap '$_THREADS' (from $_FROM) is not a positive integer" ;; esac
[ "$_THREADS" -ge 1 ] || _DIE "thread cap '$_THREADS' (from $_FROM) must be >= 1"
for _V in OMP_NUM_THREADS MKL_NUM_THREADS OPENBLAS_NUM_THREADS NUMEXPR_NUM_THREADS; do
    eval "_CUR=\${$_V:-}"
    if [ "$_EXPLICIT" -eq 1 ] || [ -z "$_CUR" ]; then eval "export $_V=\"\$_THREADS\""; fi
done
unset _V _CUR
_PRIO=""
if command -v ionice >/dev/null 2>&1; then _PRIO="ionice -c3"; fi
if command -v nice   >/dev/null 2>&1; then _PRIO="${_PRIO:+$_PRIO }nice -n 19"; fi
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$HERE"
while [ ! -d "$REPO/emfit" ]; do                 # never count ".." levels
    [ "$REPO" = "/" ] && _DIE "no repo root: walked up from $HERE to / with no emfit/ dir"
    REPO="$(dirname "$REPO")"
done
cd "$REPO" || exit 2            # --out is REPO-ROOT relative: solve from here
for _PP in "$REPO/.venv/lib/python3.12/site-packages" "$REPO/build/cpp"; do
    [ -d "$_PP" ] || continue
    case ":${PYTHONPATH:-}:" in *":$_PP:"*) : ;; *) PYTHONPATH="$_PP${PYTHONPATH:+:$PYTHONPATH}" ;; esac
done
PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}"; export PYTHONPATH; unset _PP
PY=""
for cand in ${PYTHON:-} "$REPO/.venv/bin/python3" python3; do
    [ -n "$cand" ] || continue
    command -v "$cand" >/dev/null 2>&1 || { echo "   skip $cand (not executable)"; continue; }
    "$cand" -c 'import numpy' >/dev/null 2>&1 || { echo "   skip $cand (no numpy)"; continue; }
    "$cand" -c 'import emfit.ports' >/dev/null 2>&1 || { echo "   skip $cand (no emfit.ports)"; continue; }
    PY="$cand"; echo "   choose $cand"; break
done
[ -n "$PY" ] || { echo "FAIL(preflight): no interpreter imports numpy + emfit.ports (repo $REPO)" >&2; exit 12; }
OUT="tools/host/pulse-reflection/out"          # run_pulse.py's own default
CAP_PML="$OUT/pulse_pml_capture.npz"
CAP_PEC="$OUT/pulse_pec_capture.npz"
LOG="$OUT/run_pulse.log"
_NSTEPS=3200                                   # frozen (s5)
echo "-------------------------------------------------------------------------------"
echo "pulse-reflection: TWO arms, ONE leaf apart -- is the xmax PML transparent?"
echo "  mesh      : 440 x 60 x 33 = 871200 cells, frozen, identical in both arms"
echo "  steps     : $_NSTEPS real per arm, 200 smoke;  f_pulse 5.83e9 Hz (frozen)"
echo "  arm pml   : walls xmin,xmax,ymin,ymax  (the production PML on xmax -- the leaf)"
echo "  arm pecref: walls xmin,ymin,ymax  (NO xmax layer -- the control; otherwise identical)"
echo "  out dir   : $REPO/$OUT"
echo "  threads   : $_THREADS of $_CORES ($_FROM);  priority: ${_PRIO:-none}"
echo "  cost      : ~4-10 min -- a RANGE from run_s1.sh's disagreeing note on this mesh, NOT"
echo "              measured at 3200 steps.  Watch the live meter, never the range; log: $LOG"
echo "  re-run    : existing capture SKIPPED (resume); FORCE=1 overwrites; never deleted."
echo "-------------------------------------------------------------------------------"
_RUN() {   # label, args: tee keeps the run LIVE on screen *and* in $LOG
    local LABEL="$1"; shift
    if [ "${DRYRUN:-0}" = "1" ]; then
        echo "  [$LABEL] ${_PRIO:+$_PRIO }$PY -u $HERE/run_pulse.py $*"; return 0
    fi
    $_PRIO "$PY" -u "$HERE/run_pulse.py" "$@" 2>&1 | tee -a "$LOG"
    return "${PIPESTATUS[0]}"
}
_SMOKE() { # arm, args: the real path at 200 steps; a failure STOPS the script
    local ARM="$1"; shift
    _RUN "smoke $ARM" "$@"; local ST=$?
    [ "${DRYRUN:-0}" = "1" ] && return 0
    [ "$ST" -eq 0 ] && { echo "SMOKE ok  $ARM"; return 0; }
    { echo; echo "########################################################################"
      echo "# ABORT: SMOKE arm '$ARM' FAILED (exit $ST) -- NO real solve was started.  It"
      echo "# walked the whole real path at 200 steps (cfg, leaf, recorder, capture write):"
      echo "# wiring or environment, never physics.  Read the traceback, fix it, re-run $0."
      echo "########################################################################"; } >&2
    exit "$ST"
}
_SOLVE() { # label, capture, args: SKIP an existing capture, else solve and log
    local LABEL="$1" CAP="$2"; shift 2
    if [ -f "$CAP" ] && [ "${FORCE:-0}" != "1" ]; then
        echo "SKIP   $LABEL: $CAP exists -- resuming past it.  FORCE=1 re-runs it."
        return 0
    fi
    if [ "${FORCE:-0}" = "1" ]; then _RUN "$LABEL" --force "$@"; else _RUN "$LABEL" "$@"; fi
    local ST=$?
    [ "${DRYRUN:-0}" = "1" ] && return 0
    [ "$ST" -eq 0 ] && return 0
    echo "### ABORT: the $LABEL solve FAILED (exit $ST) -- the pair is incomplete," >&2
    echo "###        so nothing was analysed.  Re-run this script to resume." >&2
    exit "$ST"
}
[ "${DRYRUN:-0}" = "1" ] || { mkdir -p "$OUT" || exit 2; }
echo "--- 1/4 SMOKE both arms: 200 steps, _smoke npz, the whole real path ---"
_SMOKE pml    --arm pml    --smoke --force --threads "$_THREADS" --out "$OUT"
_SMOKE pecref --arm pecref --smoke --force --threads "$_THREADS" --out "$OUT"
echo "--- 2/4 SOLVE pml ---"
_SOLVE pml    "$CAP_PML" --arm pml    --nsteps "$_NSTEPS" --threads "$_THREADS" --out "$OUT"
echo "--- 3/4 SOLVE pecref ---"
_SOLVE pecref "$CAP_PEC" --arm pecref --nsteps "$_NSTEPS" --threads "$_THREADS" --out "$OUT"
echo "--- 4/4 ANALYSE the pair (--analyse all) ---"
_RUN "analyse" --analyse all --threads "$_THREADS" --out "$OUT"; ASTAT=$?
if [ "${DRYRUN:-0}" = "1" ]; then echo "DRYRUN=1: nothing solved, nothing written."; exit 0; fi
if [ "$ASTAT" -eq 0 ]; then
    echo "VERDICT: analysis RAN -- read the R1/R2/R3 block above, details in $OUT/pulse_summary.json"
else
    echo "VERDICT: ANALYSIS REFUSED (exit $ASTAT) -- NO PML claim: rc 2 means the control"
    echo "         failed or the pair was refused.  Read the lines above; the captures"
    echo "         are untouched, so fixing the cause and re-running resumes at ANALYSE."
fi
echo "DONE run_pulse.sh elapsed=${SECONDS}s exit=${ASTAT}"
exit "$ASTAT"
