#!/usr/bin/env bash
# tools/host/c9/run_c9_variant.sh -- the operator's ONE entry point for the
# C9 variant regression: does the WORKING driver still write the numbers the
# PINNED driver wrote?
#
#   THE QUESTION.  The npz payload is built at run_pulse.py:2252-2261 and
#   carries no timestamp, no path, no argv and no hostname, so two runs of
#   identical code into two DIFFERENT --out dirs must produce identical
#   CONTENT.  That is the whole mechanism: the oracle solves into
#   regress/before, the working driver into regress/after, and compare_runs.py
#   decides EQUAL or DIFFERS, array by array, with no tolerance.
#
#   STAGES - always in this order, whatever order --stages names them:
#     regress   the pinned driver (git show at PINNED_COMMIT) and the working
#               driver, one arm, identical flags, then compared.
#     variants  the five DECLARED diagnostic boxes (xpad40, pml12, nc30,
#               nc45, nc60),
#               CHEAPEST FIRST, smoke then full, each into its own --out,
#               each artefact certified by check_variant_npz.py.
#
#   ONE TABLE at the end, whichever stages ran: one row per artefact
#   (STAGE LABEL ARTEFACT VERDICT), then OVERALL and the exit code.
#
#   COST.  NO 3200-step pulse run has been measured on this host.  The only
#   basis is run_s1.sh's note for the SAME mesh, which disagrees with itself:
#   0.04-0.09 s/step, i.e. ~2-5 min per 3200-step solve, so the regress pair
#   is a RANGE of roughly 4-10 min on the frozen 440x60x33 grid (871,200
#   cells).  The live meter (one line every 200 steps) is the truth: watch
#   the run, not the range.
#
#   DRYRUN=1 (--dry-run) prints every command and exits 0 unsolved: it needs
#   no git and writes no directory, no log and no npz.  FORCE=1 adds --force
#   to every driver invocation (the driver otherwise SKIPS a finished npz:
#   run_pulse.py:2081-2084).
#
#   EXIT: 0 ok; 2 usage / configuration error (the oracle guard is one of
#   them); 12 preflight; 20 a checker returned BAD; 21 a command failed;
#   22 an expected npz is missing; 10 the regression pair DIFFERED.
#   PRECEDENCE, whole run: 2 > 12 > 21 > 22 > 20 > 10 > 0.  A default run
#   (both stages) can now reach 0: nothing is a stub any more.
# =============================================================================
set -uo pipefail
_DIE() { echo "FATAL: $*" >&2; exit 2; }

PINNED_COMMIT=bbc47cd6dbe1e3472727e80875f058b2eda06d40
DRIVER_REL=tools/host/pulse-reflection/run_pulse.py
ORACLE_REL=tools/host/pulse-reflection/.oracle_bbc47cd6dbe1.py
COMPARE_REL=tools/host/c9/compare_runs.py
CHECK_REL=tools/host/c9/check_variant_npz.py
OUT_REL=tools/host/c9/out
BANKED_REL=$OUT_REL/pulse_pml_capture.npz
REGRESS_REL=$OUT_REL/regress
VARIANTS_REL=$OUT_REL/variants
CAP_NAME=pulse_pml_capture.npz
SMOKE_CAP_NAME=pulse_pml_capture_smoke.npz
FROZEN_GRID=440x60x33
FROZEN_CELLS=871200

# The FIVE declared diagnostic boxes, CHEAPEST FIRST so an early failure is
# paid for on the smallest grid.  This table is a COPY of run_pulse.py's
# VARIANT_BOXES dims (name:nx:ny:nz, verified from the driver); the driver
# itself refuses a --variant whose box disagrees with its own table, and
# check_variant_npz.py --nx/--ny/--nz, run on EVERY artefact below, is what
# catches a drift between this copy and the driver's.
_VARIANTS=(xpad40:480:60:33 pml12:446:72:33 nc30:440:84:33 nc45:440:114:33
           nc60:440:144:33)

_usage() {
    cat <<'USAGE'
usage: run_c9_variant.sh [--stages LIST] [--threads N] [--dry-run] [--help]
  --stages LIST  comma-separated subset of: regress,variants
                 (default: regress,variants; regress ALWAYS runs first)
  --threads N    solver threads (default: half the cores, rounded up)
  --dry-run      print every command, solve nothing, exit 0 (== DRYRUN=1)
  --help         this text and exit 0
env: DRYRUN=1 is --dry-run;  FORCE=1 adds --force to every driver run
exit: 0 ok | 2 usage/config | 10 DIFFERED | 12 preflight | 20 a checker
      said BAD | 21 a command failed | 22 an expected npz is missing
      (the default, both stages, can reach 0 -- nothing is a stub)
USAGE
}

_STAGES_ARG=""
_THREADS_ARG=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --stages)    [ "$#" -ge 2 ] || \
                     _DIE "--stages needs a value, e.g. --stages regress"
                     _STAGES_ARG="$2"; shift 2 ;;
        --stages=*)  _STAGES_ARG="${1#--stages=}"; shift ;;
        --threads)   [ "$#" -ge 2 ] || \
                     _DIE "--threads needs a value (e.g. --threads 4)"
                     _THREADS_ARG="$2"; shift 2 ;;
        --threads=*) _THREADS_ARG="${1#--threads=}"; shift ;;
        --dry-run)   DRYRUN=1; shift ;;
        -h|--help)   _usage; exit 0 ;;
        *)           _usage >&2
                     _DIE "unknown argument '$1'" ;;
    esac
done
export DRYRUN="${DRYRUN:-0}"
case "$DRYRUN" in
    0|1) : ;;
    *)   _DIE "DRYRUN must be 0 or 1 (got '$DRYRUN')" ;;
esac

# --- stage selection: a SET, not a sequence; regress is always executed ---
# --- before variants, whatever order the operator typed.               ---
_RUN_REGRESS=0
_RUN_VARIANTS=0
_STAGES_ARG="${_STAGES_ARG:-regress,variants}"
_IFS_SAVE=$IFS
IFS=,
for _S in $_STAGES_ARG; do
    case "$_S" in
        regress)  _RUN_REGRESS=1 ;;
        variants) _RUN_VARIANTS=1 ;;
        '')       : ;;
        *)        IFS=$_IFS_SAVE
                  _DIE "unknown stage '$_S' (known: regress, variants)" ;;
    esac
done
IFS=$_IFS_SAVE
unset _S
[ $((_RUN_REGRESS + _RUN_VARIANTS)) -ge 1 ] || \
    _DIE "--stages '$_STAGES_ARG' selects no stage"

# ---------------------------------------------------------------------------
# THE TABLE -- and the trap that guarantees it -- is armed HERE, ABOVE the
# interpreter hunt and ABOVE the structural preflight, because exit 12 (no
# usable interpreter, a missing file, no git) and exit 2 (the oracle guard,
# raised deep inside stage regress) must print it too.  A run that ends
# before a stage started has no rows at all, and no cell here is ever a
# value that was not measured.  --help and a bad argument exit ABOVE this
# block, so the usage text is never followed by a table on stdout.
# ---------------------------------------------------------------------------
RULE="$(printf '%*s' 79 '' | tr ' ' '-')"
_LOG_ON=0   # the log block below turns this on; until then, screen only

# --- output helpers: LIVE on the terminal AND complete in $LOG ----------
_SAY() {   # one line to the screen and (unless DRYRUN) to the log too
    if [ "$_LOG_ON" = "1" ]; then
        printf '%s\n' "$*" | tee -a "$LOG"
    else
        printf '%s\n' "$*"
    fi
}
_SAY_ERR() {   # the same, for stderr
    printf '%s\n' "$*" >&2
    [ "$_LOG_ON" = "1" ] && printf '%s\n' "$*" >> "$LOG"
    return 0
}
# --- the whole run's verdicts: the flags the exit code is built from -----
# PRECEDENCE, the ONE statement of it (honoured by _precedence below):
#   2  usage / configuration   (immediate exit, never combined)
#   12 preflight               (immediate exit, never combined)
#   21 if ANY command failed
#   else 22 if ANY expected npz is missing
#   else 20 if ANY checker returned BAD
#   else 10 if the regression pair DIFFERED
#   else 0
_FAILED=0       # 21: a driver / command exited non-zero
_MISSING=0      # 22: a command exited 0 but its npz is not there
_BAD=0          # 20: check_variant_npz.py rejected an artefact
_DIFFERS=0      # 10: compare_runs.py says the regression pair drifted
_S_STAGE=()
_S_LABEL=()
_S_ART=()
_S_VERDICT=()
_SUMMARY_DONE=0
_row() {   # stage label artefact verdict -- one row of the end table
    local N=${#_S_STAGE[@]}
    _S_STAGE[$N]="$1"
    _S_LABEL[$N]="$2"
    _S_ART[$N]="$3"
    if [ "$DRYRUN" = "1" ]; then
        # A dry run measures NOTHING, so no row may show a verdict -- the
        # same discipline as the EQUAL lines in stage regress.
        _S_VERDICT[$N]="<not measured>"
    else
        _S_VERDICT[$N]="${4:-?}"
    fi
}

_precedence() {   # -> 0/10/20/21/22; see the block comment above
    if [ "$_FAILED" -eq 1 ]; then return 21; fi
    if [ "$_MISSING" -eq 1 ]; then return 22; fi
    if [ "$_BAD" -eq 1 ]; then return 20; fi
    if [ "$_DIFFERS" -eq 1 ]; then return 10; fi
    return 0
}

_summary() {   # exit-code -- the table, printed once on EVERY exit path
    local I N O W
    [ "$_SUMMARY_DONE" = "1" ] && return 0
    _SUMMARY_DONE=1
    _SAY "$RULE"
    N=${#_S_STAGE[@]}
    if [ "$DRYRUN" = "1" ]; then
        _SAY "SUMMARY (dry-run: a PLAN -- nothing solved, compared or"
        _SAY "         checked; the paths are the ones it WOULD write)"
    else
        _SAY "SUMMARY  (one row per artefact; paths under $OUT_REL)"
    fi
    if [ "$N" -eq 0 ]; then
        _SAY "  (no artefact rows: the run ended before the first one)"
    else
        _SAY "$(printf '  %-9s %-16s %-49s %s' STAGE LABEL ARTEFACT \
              VERDICT)"
        I=0
        while [ "$I" -lt "$N" ]; do
            _SAY "$(printf '  %-9s %-16s %-49s %s' "${_S_STAGE[$I]}" \
                  "${_S_LABEL[$I]}" "${_S_ART[$I]}" \
                  "${_S_VERDICT[$I]}")"
            I=$(( I + 1 ))
        done
    fi
    case "$1" in
        0)  O=OK        ; W="nothing failed" ;;
        10) O=DIFFERS   ; W="the regression pair drifted" ;;
        20) O=BAD       ; W="a checker rejected an artefact" ;;
        21) O=FAILED    ; W="a command failed" ;;
        22) O=MISSING   ; W="an expected npz is missing" ;;
        12) O=PREFLIGHT ; W="preflight failed" ;;
        2)  O=CONFIG    ; W="usage / configuration error" ;;
        *)  O=FAILED    ; W="unclassified failure" ;;
    esac
    if [ "$DRYRUN" = "1" ]; then
        _SAY "OVERALL PLAN (dry-run)  exit=$1  (nothing was measured)"
    else
        _SAY "OVERALL $O  exit=$1  ($W)"
    fi
}
# =============================================================================
# The summary must appear ONCE on EVERY path -- a stage that exits early (a
# failed solve, a missing npz) must not swallow it.  _summary is idempotent,
# so the tail's own call makes the trap's one a no-op.  Both the function and
# the trap sit ABOVE every exit path -- preflight and the oracle guard
# included -- so no path can now end without a table.
# =============================================================================
_summary_exit() { _summary "$1"; }
trap '_summary_exit $?' EXIT

_CORES="$(nproc 2>/dev/null || true)"
case "$_CORES" in ''|*[!0-9]*) _CORES=1 ;; esac
[ "$_CORES" -ge 1 ] || _CORES=1
_HALF=$(( (_CORES + 1) / 2 )); [ "$_HALF" -ge 1 ] || _HALF=1
if [ -n "$_THREADS_ARG" ]; then
    _THREADS="$_THREADS_ARG"; _FROM="--threads"
else
    _THREADS="$_HALF"; _FROM="default, half of $_CORES cores"
fi
case "$_THREADS" in ''|*[!0-9]*)
    _DIE "thread cap '$_THREADS' (from $_FROM) is not a positive integer" ;;
esac
[ "$_THREADS" -ge 1 ] || \
    _DIE "thread cap '$_THREADS' (from $_FROM) must be >= 1"
for _V in OMP_NUM_THREADS MKL_NUM_THREADS OPENBLAS_NUM_THREADS \
          NUMEXPR_NUM_THREADS; do
    eval "export $_V=\"\$_THREADS\""
done
unset _V
_PRIO=""
command -v ionice >/dev/null 2>&1 && _PRIO="ionice -c3"
if command -v nice >/dev/null 2>&1; then
    _PRIO="${_PRIO:+$_PRIO }nice -n 19"
fi

# --- repo root, by walking up for emfit/ --------------------------------
# LOAD-BEARING: --out is resolved against the CWD (run_pulse.py:789) and the
# driver's own default OUT_DIR is repo-root relative (run_pulse.py:62), so
# without this walk-up and the cd below, every artefact -- and every npz the
# comparison reads -- would land in whatever directory the operator stood in.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$HERE"
while [ ! -d "$REPO/emfit" ]; do
    [ "$REPO" = "/" ] && \
        _DIE "no repo root: walked up from $HERE to / with no emfit/ dir"
    REPO="$(dirname "$REPO")"
done
cd "$REPO" || exit 2

for _PP in "$REPO/.venv/lib/python3.12/site-packages" "$REPO/build/cpp"; do
    [ -d "$_PP" ] || continue
    case ":${PYTHONPATH:-}:" in
        *":$_PP:"*) : ;;
        *) PYTHONPATH="$_PP${PYTHONPATH:+:$PYTHONPATH}" ;;
    esac
done
PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}"; export PYTHONPATH; unset _PP
PY=""
for cand in ${PYTHON:-} "$REPO/.venv/bin/python3" python3; do
    [ -n "$cand" ] || continue
    command -v "$cand" >/dev/null 2>&1 || {
        echo "   skip $cand (not executable)"; continue; }
    "$cand" -c 'import numpy' >/dev/null 2>&1 || {
        echo "   skip $cand (no numpy)"; continue; }
    "$cand" -c 'import emfit.ports' >/dev/null 2>&1 || {
        echo "   skip $cand (no emfit.ports)"; continue; }
    PY="$cand"; echo "   choose $cand"; break
done
[ -n "$PY" ] || {
    echo "FAIL(preflight): no interpreter imports numpy + emfit.ports" \
         "(repo $REPO)" >&2
    exit 12; }
_NUMPY="$("$PY" -c 'import numpy; print(numpy.__version__)' 2>/dev/null)" || \
    _NUMPY="?"
echo "   numpy $_NUMPY on $PY"

# --- structural preflight: every branch below is FATAL (exit 12) --------
if [ ! -f "$REPO/$DRIVER_REL" ]; then
    echo "FAIL(preflight): $DRIVER_REL is missing" >&2; exit 12
fi
if [ ! -f "$REPO/$COMPARE_REL" ]; then
    echo "FAIL(preflight): $COMPARE_REL is missing" >&2; exit 12
fi
if [ "$_RUN_VARIANTS" -eq 1 ] && [ ! -f "$REPO/$CHECK_REL" ]; then
    echo "FAIL(preflight): $CHECK_REL is missing (variants needs it)" >&2
    exit 12
fi

# --- the log: everything the operator sees lands in it, in order --------
LOG="$OUT_REL/c9_variant_$(date -u +%Y%m%dT%H%M%SZ).log"
_LOG_ON=0
if [ "$DRYRUN" = "1" ]; then
    echo "   dry-run: no log, no directory and no npz will be written"
else
    mkdir -p "$OUT_REL" || exit 2
    : > "$LOG" || exit 2
    _LOG_ON=1
fi

_exec() {   # script, args... -- never a bare pipe: PIPESTATUS is the rc
    local SCRIPT="$1"; shift
    local CMD A
    CMD="${_PRIO:+$_PRIO }$PY -u $SCRIPT"
    for A in "$@"; do CMD="$CMD $A"; done
    _SAY "  \$ $CMD"
    [ "$DRYRUN" = "1" ] && return 0
    $_PRIO "$PY" -u "$SCRIPT" "$@" 2>&1 | tee -a "$LOG"
    return "${PIPESTATUS[0]}"
}
_cmp_dirs() {   # dir_a dir_b -- 0 EQUAL, 1 DIFFERS, 2 usage / not-a-dir
    local CMD A
    CMD="$PY -u $COMPARE_REL"
    for A in "$1" "$2"; do CMD="$CMD $A"; done
    _SAY "  \$ $CMD"
    [ "$DRYRUN" = "1" ] && return 0
    "$PY" -u "$COMPARE_REL" "$1" "$2" 2>&1 | tee -a "$LOG"
    return "${PIPESTATUS[0]}"
}

_check_npz() {   # npz nx ny nz -- 0 OK, 1 BAD, 2 usage / unreadable
    local CMD
    CMD="$PY -u $CHECK_REL $1 --nx $2 --ny $3 --nz $4"
    _SAY "  \$ $CMD"
    [ "$DRYRUN" = "1" ] && return 0
    "$PY" -u "$CHECK_REL" "$1" --nx "$2" --ny "$3" --nz "$4" 2>&1 \
        | tee -a "$LOG"
    return "${PIPESTATUS[0]}"
}

# --- git: only when NOT dry-run; this container has no git binary -------
if [ "$DRYRUN" = "1" ]; then
    _SAY "dry-run: would verify git cat-file -e $PINNED_COMMIT^{commit}"
    _SAY "dry-run: would verify $DRIVER_REL exists in $PINNED_COMMIT"
else
    if ! command -v git >/dev/null 2>&1; then
        echo "FAIL(preflight): no git on PATH -- the oracle cannot be read" >&2
        exit 12
    fi
    git -C "$REPO" cat-file -e "$PINNED_COMMIT^{commit}" 2>/dev/null || {
        echo "FAIL(preflight): $PINNED_COMMIT is not a commit here" >&2
        exit 12; }
    git -C "$REPO" cat-file -e "$PINNED_COMMIT:$DRIVER_REL" 2>/dev/null || {
        echo "FAIL(preflight): $DRIVER_REL is not in $PINNED_COMMIT" >&2
        exit 12; }
fi

_SAY "$RULE"
_SAY "C9 variant regression: the PINNED driver vs the WORKING driver."
_SAY "  repo      : $REPO"
_SAY "  pinned    : $PINNED_COMMIT"
_SAY "  oracle    : $ORACLE_REL"
_SAY "              (git show at the pinned commit; NEVER the working tree)"
_SAY "  driver    : $DRIVER_REL (the working tree, as it stands)"
_SAY "  compare   : $COMPARE_REL (array by array, exact, no tolerance)"
_SAY "  banked    : $BANKED_REL (informational only, never a gate)"
if [ "$_LOG_ON" = "1" ]; then
    _SAY "  log       : $LOG (live)"
else
    _SAY "  log       : dry-run: none is written (would be $LOG)"
fi
_SAY "  threads   : $_THREADS of $_CORES ($_FROM);  priority: ${_PRIO:-none}"
_SAY "  force     : ${FORCE:-0} (1 = --force on every driver run)"
_SAY "  dry-run   : $DRYRUN (1 = print the plan, solve nothing)"
if [ "$_RUN_REGRESS" -eq 1 ]; then
_SAY "  stage regress   ON  -- TWO full 3200-step solves on the frozen"
_SAY "                       440x60x33 grid (871,200 cells), one per driver:"
_SAY "                        1. oracle  --arm pml --capture-signals into"
_SAY "                           regress/before"
_SAY "                        2. working --arm pml --capture-signals into"
_SAY "                           regress/after"
_SAY "                        then compare_runs.py before after, exact."
_SAY "                        COST: a RANGE of ~4-10 min for the pair"
_SAY "                        (0.04-0.09 s/step, run_s1.sh's note; never"
_SAY "                        measured on this host).  Watch the live meter,"
_SAY "                        not the range."
fi
if [ "$_RUN_VARIANTS" -eq 1 ]; then
_SAY "  stage variants  ON  -- FIVE declared diagnostic boxes, CHEAPEST"
_SAY "                       FIRST, smoke then full, each its own --out:"
_SAY "                        1. xpad40 480x60x33  (950,400 cells, +9.1%)"
_SAY "                        2. pml12  446x72x33  (1,059,696, +21.6%)"
_SAY "                        3. nc30   440x84x33  (1,219,680, +40.0%)"
_SAY "                        4. nc45   440x114x33 (1,655,280, +90.0%)"
_SAY "                        5. nc60   440x144x33 (2,090,880, +140.0%)"
_SAY "                        ten runs: five 200-step smokes + five full"
_SAY "                        3200-step solves, then check_variant_npz.py"
_SAY "                        --nx/--ny/--nz on every artefact."
_SAY "                        COST: a RANGE, never measured on this host."
_SAY "                        Watch the live run, not the range."
fi
_SAY "$RULE"

# =============================================================================
# _oracle -- write the PINNED driver out of git and prove it is not the
# working tree.  A regression against a byte-identical file is vacuous, so
# this guard is the whole point of the stage and it does not soften.
# =============================================================================
_oracle() {
    local RBLOB RLINES RSIZE RSHA GERR GRC
    if [ "$DRYRUN" = "1" ]; then
        _SAY "dry-run: would run:"
        _SAY "  git -C \"\$REPO\" show $PINNED_COMMIT:$DRIVER_REL"
        _SAY "    > $ORACLE_REL"
        _SAY "dry-run: would then require a non-empty file of > 3000 lines"
        _SAY "dry-run: would then cmp -s $ORACLE_REL $DRIVER_REL (guard)"
        return 0
    fi
    _SAY "--- oracle: git show $PINNED_COMMIT:$DRIVER_REL > $ORACLE_REL"
    GERR=$( { git -C "$REPO" show "$PINNED_COMMIT:$DRIVER_REL" \
              > "$ORACLE_REL"; } 2>&1 )
    GRC=$?
    if [ "$GRC" -ne 0 ]; then
        _SAY_ERR "### oracle: git show failed (rc $GRC): $GERR"
        exit 21
    fi
    RSIZE=$(wc -c < "$ORACLE_REL" 2>/dev/null || echo 0)
    RLINES=$(wc -l < "$ORACLE_REL" 2>/dev/null || echo 0)
    if [ "${RSIZE:-0}" -lt 1 ] || [ "${RLINES:-0}" -le 3000 ]; then
        _SAY_ERR "### oracle: $ORACLE_REL is $RSIZE bytes / $RLINES lines."
        _SAY_ERR "###         A failed git show leaves an empty file, so this"
        _SAY_ERR "###         is a failed write, not a short driver."
        exit 21
    fi
    RBLOB=$(git -C "$REPO" rev-parse "$PINNED_COMMIT:$DRIVER_REL" 2>/dev/null)
    [ -n "$RBLOB" ] || RBLOB="?"
    RSHA=$(sha256sum "$ORACLE_REL" | cut -d' ' -f1)
    _SAY "  blob      : $RBLOB  ($PINNED_COMMIT:$DRIVER_REL)"
    _SAY "  sha256    : $RSHA  $ORACLE_REL"
    _SAY "  bytes     : $RSIZE"
    _SAY "  lines     : $RLINES"
    if cmp -s "$ORACLE_REL" "$DRIVER_REL"; then
        _SAY_ERR "$RULE"
        _SAY_ERR "# ORACLE GUARD: the pinned oracle is BYTE-IDENTICAL to the"
        _SAY_ERR "# working driver $DRIVER_REL."
        _SAY_ERR "#"
        _SAY_ERR "# The pair would then compare that file with ITSELF: it can"
        _SAY_ERR "# print EQUAL, whatever the code does.  The regression would"
        _SAY_ERR "# VACUOUS, and PINNED_COMMIT=$PINNED_COMMIT"
        _SAY_ERR "# is almost certainly the WRONG commit -- e.g. the working"
        _SAY_ERR "# tree's own HEAD rather than the frozen revision."
        _SAY_ERR "#"
        _SAY_ERR "# Nothing was solved.  Fix PINNED_COMMIT; it does not"
        _SAY_ERR "# soften and has no override."
        _SAY_ERR "$RULE"
        exit 2
    fi
    _SAY "  guard     : differs from the working driver (not vacuous) -- ok"
}

# =============================================================================
# stage regress
# =============================================================================
_stage_regress() {
    local BRC=0 ARC=0 CRC=0 IRC=0 RC=0 SZ SH D
    # The ARTEFACT column is a FIXED 49 chars and the variants rows already
    # print $OUT_REL-relative paths, so a regress row that kept the $OUT_REL/
    # prefix would render wider than every variants row.  Strip it once, here,
    # and every regress artefact goes through ART_R: "regress/..." still
    # cannot be mistaken for "variants/...".
    local ART_R="${REGRESS_REL#$OUT_REL/}"
    local ART_B="$ART_R/before/$CAP_NAME"
    local ART_A="$ART_R/after/$CAP_NAME"
    local ART_C="$ART_R/before vs $ART_R/after"
    _SAY "=== stage regress ==="
    _oracle
    if [ "$DRYRUN" = "1" ]; then
        _SAY "dry-run: would mkdir -p $REGRESS_REL/before $REGRESS_REL/after"
    else
        mkdir -p "$REGRESS_REL/before" "$REGRESS_REL/after" || exit 2
    fi
    local ARGS
    # The SAME --threads on both sides, on purpose: a thread-ordering effect
    # must not be able to masquerade as a code change.
    ARGS=(--arm pml --capture-signals --threads "$_THREADS" \
          --out "$REGRESS_REL/before")
    [ "${FORCE:-0}" = "1" ] && ARGS=(--force "${ARGS[@]}")
    _SAY "--- 1/3 BEFORE: the PINNED driver at $PINNED_COMMIT"
    _exec "$REPO/$ORACLE_REL" "${ARGS[@]}"; BRC=$?
    if [ "$BRC" -ne 0 ]; then
        _FAILED=1
        _row regress before "$ART_B" FAILED
        _SAY_ERR "### regress: the ORACLE solve failed (rc $BRC): nothing to"
        _SAY_ERR "###          compare against; the working solve was not run."
        exit 21
    fi
    _row regress before "$ART_B" OK
    ARGS=(--arm pml --capture-signals --threads "$_THREADS" \
          --out "$REGRESS_REL/after")
    [ "${FORCE:-0}" = "1" ] && ARGS=(--force "${ARGS[@]}")
    _SAY "--- 2/3 AFTER: the WORKING driver, $DRIVER_REL"
    _exec "$REPO/$DRIVER_REL" "${ARGS[@]}"; ARC=$?
    if [ "$ARC" -ne 0 ]; then
        _FAILED=1
        _row regress after "$ART_A" FAILED
        _SAY_ERR "### regress: the WORKING solve failed (rc $ARC): nothing to"
        _SAY_ERR "###          compare.  The oracle npz is untouched."
        exit 21
    fi
    _row regress after "$ART_A" OK
    if [ "$DRYRUN" != "1" ]; then
        for D in before after; do
            if [ ! -f "$REPO/$REGRESS_REL/$D/$CAP_NAME" ]; then
                _MISSING=1
                _row regress "$D" "$ART_R/$D/$CAP_NAME" MISSING
                _SAY_ERR "### regress: $REGRESS_REL/$D/$CAP_NAME is MISSING --"
                _SAY_ERR "###          a solve exited 0 but wrote no capture."
                exit 22
            fi
        done
    fi
    _SAY "--- 3/3 COMPARE: $REGRESS_REL/before vs $REGRESS_REL/after"
    _cmp_dirs "$REGRESS_REL/before" "$REGRESS_REL/after"; CRC=$?
    [ "$DRYRUN" = "1" ] && CRC=3   # 3 = "not compared" (dry run)
    case "$CRC" in
        0) _SAY "EQUAL    the two runs wrote the same arrays: no drift."
           _row regress compare "$ART_C" EQUAL
           RC=0 ;;
        3) _SAY "dry-run: would report EQUAL or DIFFERS -- nothing was"
           _SAY "         compared, so this is a PLAN, not a result."
           _row regress compare "$ART_C" EQUAL    # dry-run: overridden
           RC=0 ;;
        1) _SAY_ERR "DIFFERS  the working driver no longer reproduces the"
           _SAY_ERR "         pinned one -- read compare_runs.py's own lines"
           _SAY_ERR "         above: it names the key, shape and value."
           _DIFFERS=1
           _row regress compare "$ART_C" DIFFERS
           RC=10 ;;
        *) _SAY_ERR "### compare_runs.py failed (rc $CRC): usage error or a"
           _SAY_ERR "### directory is gone."
           exit 21 ;;
    esac
    # ---- INFORMATIONAL ONLY: a banked earlier capture, never a gate ----
    _SAY "--- INFO banked capture (information, never a gate) ---"
    if [ -f "$REPO/$BANKED_REL" ]; then
        SZ=$(wc -c < "$REPO/$BANKED_REL" 2>/dev/null || echo '?')
        SH=$(sha256sum "$REPO/$BANKED_REL" | cut -d' ' -f1)
        _SAY "INFO banked    $BANKED_REL  $SZ bytes  sha256 $SH"
        if [ "$DRYRUN" = "1" ]; then
            _SAY "dry-run: would mkdir -p $REGRESS_REL/banked"
            _SAY "dry-run: would copy:"
            _SAY "  cp -p $BANKED_REL $REGRESS_REL/banked/$CAP_NAME"
        else
            mkdir -p "$REGRESS_REL/banked" || exit 2
            cp -p "$REPO/$BANKED_REL" "$REGRESS_REL/banked/$CAP_NAME" || \
                exit 21
        fi
        for D in before after; do
            _cmp_dirs "$REGRESS_REL/banked" "$REGRESS_REL/$D"; IRC=$?
            [ "$DRYRUN" = "1" ] && IRC=3
            case "$IRC" in
                0) _SAY "INFO banked-vs-$D  EQUAL" ;;
                3) _SAY "dry-run: would report banked-vs-$D (not compared)" ;;
                1) _SAY "INFO banked-vs-$D  DIFFERENT -- information, NOT a"
                   _SAY "     failure: the banked file predates this run." ;;
                *) _SAY "INFO banked-vs-$D  compare failed (rc $IRC; not a"
                   _SAY "     gate, so the exit code is unchanged)." ;;
            esac
            _row regress "banked-vs-$D" \
                 "$ART_R/banked vs $ART_R/$D" INFO
        done
    else
        _SAY "INFO banked capture absent, skipped"
    fi
    return "$RC"
}

# =============================================================================
# stage variants -- the five DECLARED diagnostic boxes of run_pulse.py, each
# solved smoke-first then full into its own --out and certified by
# check_variant_npz.py.  A broken run is RECORDED and the stage continues:
# one bad variant must not throw away the other runs.
# =============================================================================
_pct() {   # cells -- "+9.1%" versus the frozen grid, to one decimal place
    local D S
    D=$(( ($1 * 1000 + FROZEN_CELLS / 2) / FROZEN_CELLS - 1000 ))
    S="+"
    if [ "$D" -lt 0 ]; then S="-"; D=$(( -D )); fi
    printf '%s%d.%d%%' "$S" "$(( D / 10 ))" "$(( D % 10 ))"
}

_variant_run() {   # name label nx ny nz cells pct runno-of-2-per-variant
    local VN=$1 LB=$2 NX=$3 NY=$4 NZ=$5 CELLS=$6 PCT=$7 N=$8
    local DIR CAP CR ARGS TOT
    # Two runs per declared variant; the denominator is derived from the
    # table so adding a box cannot leave an "$N/6" that no longer counts.
    TOT=$(( 2 * ${#_VARIANTS[@]} ))
    DIR="$VARIANTS_REL/$VN/$LB"
    CAP=$CAP_NAME
    [ "$LB" = "smoke" ] && CAP=$SMOKE_CAP_NAME
    _SAY "--- variants $N/$TOT  $VN $LB: ${NX}x${NY}x${NZ} = $CELLS cells,"
    _SAY "                   $PCT versus the frozen $FROZEN_GRID grid"
    # The SAME --arm and --threads as the regress pair: a thread-ordering
    # effect must not be able to masquerade as a box's own numbers.
    ARGS=(--arm pml --variant "$VN" --capture-signals --threads "$_THREADS"
          --out "$DIR")
    [ "$LB" = "smoke" ] && ARGS=(--smoke "${ARGS[@]}")
    [ "${FORCE:-0}" = "1" ] && ARGS=(--force "${ARGS[@]}")
    if [ "$DRYRUN" = "1" ]; then
        _SAY "dry-run: would mkdir -p $DIR"
    else
        mkdir -p "$DIR" || exit 2
    fi
    _exec "$REPO/$DRIVER_REL" "${ARGS[@]}"; CR=$?
    if [ "$CR" -ne 0 ]; then
        _FAILED=1
        _row variants "$VN $LB" "variants/$VN/$LB/$CAP" FAILED
        _SAY_ERR "### variants: $VN $LB driver failed (rc $CR) -- recorded"
        _SAY_ERR "###           FAILED; the remaining runs continue."
        return 0
    fi
    if [ "$DRYRUN" != "1" ] && [ ! -f "$REPO/$DIR/$CAP" ]; then
        _MISSING=1
        _row variants "$VN $LB" "variants/$VN/$LB/$CAP" MISSING
        _SAY_ERR "### variants: $DIR/$CAP is MISSING -- the driver exited 0"
        _SAY_ERR "###           and wrote no capture; recorded MISSING."
        return 0
    fi
    _SAY "--- variants: certify $DIR/$CAP"
    _check_npz "$REPO/$DIR/$CAP" "$NX" "$NY" "$NZ"; CR=$?
    case "$CR" in
        0) _row variants "$VN $LB" "variants/$VN/$LB/$CAP" OK ;;
        *) _BAD=1
           _row variants "$VN $LB" "variants/$VN/$LB/$CAP" BAD
           _SAY_ERR "### variants: check_variant_npz.py rejected $CAP"
           _SAY_ERR "###           for $VN $LB (rc $CR) -- recorded BAD." ;;
    esac
    return 0
}

_stage_variants() {
    local V VN NX NY NZ CELLS PCT N
    _SAY "=== stage variants ==="
    _SAY "  five declared diagnostic boxes, CHEAPEST FIRST; each run gets"
    _SAY "  its own --out because every variant writes the SAME file name."
    N=0
    for V in "${_VARIANTS[@]}"; do
        IFS=: read -r VN NX NY NZ <<< "$V"
        CELLS=$(( NX * NY * NZ ))
        PCT="$(_pct "$CELLS")"
        N=$(( N + 1 ))
        _variant_run "$VN" smoke "$NX" "$NY" "$NZ" "$CELLS" "$PCT" "$N"
        N=$(( N + 1 ))
        _variant_run "$VN" full "$NX" "$NY" "$NZ" "$CELLS" "$PCT" "$N"
    done
    return 0
}


if [ "$_RUN_REGRESS" -eq 1 ]; then
    _stage_regress
fi
if [ "$_RUN_VARIANTS" -eq 1 ]; then
    _stage_variants
fi
# ONE authority for the exit code, whatever the stages returned: see the
# PRECEDENCE comment above _precedence.
_precedence; _RC=$?
_summary "$_RC"
_SAY "DONE run_c9_variant.sh elapsed=${SECONDS}s exit=${_RC}"
exit "$_RC"
