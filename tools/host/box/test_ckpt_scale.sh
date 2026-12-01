#!/usr/bin/env bash
# =============================================================================
# test_ckpt_scale.sh -- the checkpoint acceptance test at PRODUCTION SCALE.
#
# tools/host/box/test_ckpt_resume.sh proves checkpoint/resume is CORRECT on a
# small box.  This proves it still HOLDS on the box the project actually runs:
#
#   R    a reference solve of the production box, NO checkpointing     (~19 min)
#   S    the same box WITH --ckpt-dir, SIGTERMed once a checkpoint at
#        step >= --kill-at exists (grace window, then SIGKILL), then
#        resumed to the end: the resumed run must reach the last step   (~19 min)
#   CMP  R's dump vs S's dump, per key .tobytes(): BIT-IDENTICAL
#
# What only this test can catch, and the small box cannot:
#   * the checkpoint PAYLOAD at production size (e/h are 871200-element fields;
#     the pair is ~42 MB) -- a save that fsyncs a gigabyte inside the step loop
#     is a stall the small box never feels;
#   * the resume path restoring a state that big through restore_arrays() with
#     the shape/dtype checks it does;
#   * --ckpt-keep pruning a real directory while the run continues;
#   * the budget/LEDGER state (n_samples, accumulated flux) carried across a
#     kill at 20 % of the run, not at 2 %.
#
# What it deliberately does NOT do (say it, do not imply otherwise):
#   * one host, one geometry (base, 440x60x33).  A pass here is evidence about
#     THIS box; it is not a proof for --n-sub 12 or --pec-walls;
#   * it does not prove crash safety under a torn write unless a tear actually
#     happens -- it CHECKS for torn pairs and reports them, so a tear that does
#     occur fails the stage, but a run with no tear says nothing about one;
#   * it does not exercise the fingerprint-mismatch refusal (that is T2b/T2d
#     in test_ckpt_resume.sh, which is cheap and already covers it).
#
# COST.  871200 cells * 3750 steps at the measured 3.47e-07 s/(cell*step) is
# ~0.30 s/step, i.e. ~19 min per solve and ~40 min for R + S.  --plan prints
# this arithmetic and runs NOTHING.
#
# USAGE
#   bash tools/host/box/test_ckpt_scale.sh --plan        # cost + what it does
#   bash tools/host/box/test_ckpt_scale.sh               # all stages, new $WORK
#   bash tools/host/box/test_ckpt_scale.sh --status      # what the work dir has
#   bash tools/host/box/test_ckpt_scale.sh --list
#   bash tools/host/box/test_ckpt_scale.sh --work temp/ckpt_scale/x --reuse
#   bash tools/host/box/test_ckpt_scale.sh --stages R,S,CMP
#
# SAFETY.  Everything it writes lives under $WORK.  It refuses to start while a
# solve looks live (same guard as test_ckpt_resume.sh) unless --force is given.
# The only rm -rf is of $WORK/ckpt, which is a path it validated itself.
# =============================================================================
set -euo pipefail

CKPT_PREFIX=ckpt-scale

# --- shared machinery: ckpt_test_lib.sh OWNS it -------------------------------
CKPT_LIB_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
CKPT_LIB="$CKPT_LIB_DIR/ckpt_test_lib.sh"
[ -f "$CKPT_LIB" ] || { printf '[ckpt-scale] FATAL: %s not found\n' "$CKPT_LIB" >&2
                        exit 2; }
# shellcheck source=tools/host/box/ckpt_test_lib.sh
. "$CKPT_LIB"

# --- the box: boxstudy's own "production box", nothing typed twice -----------
PROD_NX=440
PROD_NY=60            # variant 'base' under --n-pml 2 --n-clean 4
PROD_NZ=33
PROD_CELLS=$(( PROD_NX * PROD_NY * PROD_NZ ))          # 871200
PROD_NSTEPS=3750                                       # 2400 warm + 1350 acc
S_PER_CELL_STEP=0.00000034681                          # measured on this host
PRED_PAIR_BYTES=$(( 6 * PROD_CELLS * 8 ))              # e + h, float64: ~42 MB

VARIANT=${CKPT_VARIANT:-base}
PY=${PYTHON:-python3}
NPML=${CKPT_NPML:-2}
NCLEAN=${CKPT_NCLEAN:-4}
NSUB=${CKPT_NSUB:-6}

WORK=""
REUSE=0
FORCE=0
SMOKE=0
PLAN=0
STATUS=0
STAGES_SEL=""
REDO_SEL=""
EVERY=250             # boxstudy's own default interval
KEEP=2
KILL_AT=0             # 0 = 3 * EVERY, resolved below
MIN_PAIR_MB=100       # the operator's gate on one checkpoint pair
SOLVE_RC=0
SOLVE_PID=0
KILLED=0
LAST_PRINTED=0
WATCH_DIR=""
SOLVE_TIMEOUT=0
SOLVE_MAX=${CKPT_MAX_SECONDS:-7200}    # two production solves fit inside this

ALL_STAGES=(R S CMP)
STAGE_DESC=(
  "R    reference: production box, NO checkpointing -> r.npz (~19 min)"
  "S    same box with --ckpt-dir, SIGTERM at step >= --kill-at, then --resume -> s.npz (~19 min)"
  "CMP  cmp_npz r.npz s.npz: every key bit-identical (seconds)"
)

usage() {
  sed -n '2,50p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  printf '\nSTAGES\n'
  printf '  %s\n' "${STAGE_DESC[@]}"
  printf '\nOPTIONS\n'
  cat <<'EOF'
  --work PATH        state dir (default temp/ckpt_scale/<UTC stamp>)
  --reuse            use --work as a stable path and reuse recorded PASSes
  --force            start even if a solve looks live (default: refuse)
  --stages LIST      comma list, default all (R,S,CMP)
  --redo LIST        force these stages to run again even if PASS is recorded
  --every N          checkpoint interval, default 250 steps
  --keep K           checkpoints kept, default 2
  --kill-at N        SIGTERM once a pair at step >= N exists (default 3*every)
  --min-pair-mb N    the pair-size gate, default 100 (0 disables it)
  --plan             print the cost arithmetic and exit; runs NOTHING
  --smoke            do not require the production geometry (small-box dry run)
  --status           print what this work dir already holds, then exit
  --list             print the stages and exit
  -h, --help         this text
EOF
}

# --- arguments ---------------------------------------------------------------
while [ $# -gt 0 ]; do
  case "$1" in
    --work)        WORK=${2:?--work needs a path}; shift 2 ;;
    --reuse)       REUSE=1; shift ;;
    --force)       FORCE=1; shift ;;
    --smoke)       SMOKE=1; shift ;;
    --plan)        PLAN=1; shift ;;
    --status)      STATUS=1; shift ;;
    --stages)      STAGES_SEL=${2:?--stages needs a list}; shift 2 ;;
    --redo)        REDO_SEL=${2:?--redo needs a list}; shift 2 ;;
    --every)       EVERY=${2:?--every needs N}; shift 2 ;;
    --keep)        KEEP=${2:?--keep needs K}; shift 2 ;;
    --kill-at)     KILL_AT=${2:?--kill-at needs N}; shift 2 ;;
    --min-pair-mb) MIN_PAIR_MB=${2:?--min-pair-mb needs N}; shift 2 ;;
    --list)        printf '  %s\n' "${STAGE_DESC[@]}"; exit 0 ;;
    -h|--help)     usage; exit 0 ;;
    *)             die "unknown argument '$1' (try --help)" ;;
  esac
done

for _v in EVERY KEEP KILL_AT MIN_PAIR_MB; do
  case "${!_v}" in ''|*[!0-9]*) die "$_v must be a whole number" ;; esac
done
unset _v
[ "$EVERY" -ge 1 ] || die "--every $EVERY keeps nothing (boxstudy refuses it)"
[ "$KEEP" -ge 1 ] || die "--keep $KEEP keeps nothing (boxstudy refuses it)"
[ "$KILL_AT" -gt 0 ] || KILL_AT=$(( 3 * EVERY ))
[ $(( NSUB % 6 )) -eq 0 ] || die "n_sub $NSUB is not a multiple of 6"
[ "$NCLEAN" -gt "$NPML" ] || die "n_clean ($NCLEAN) must exceed n_pml ($NPML)"

for _lst in "$STAGES_SEL" "$REDO_SEL"; do
  [ -n "$_lst" ] || continue
  IFS=',' read -r -a _want <<< "$_lst"
  for _w in "${_want[@]}"; do
    _ok=0
    for _a in "${ALL_STAGES[@]}"; do [ "$_w" = "$_a" ] && _ok=1; done
    [ "$_ok" -eq 1 ] || die "unknown stage '$_w' (known: ${ALL_STAGES[*]})"
  done
done

# --- where we are: run from the repo root, like the production launcher ------
SELF=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd -- "$SELF/../../.." && pwd)
BS="tools/host/box/boxstudy.py"
cd "$REPO"
[ -f "$BS" ] || die "$BS not found under $REPO"
command -v "$PY" >/dev/null 2>&1 || die "$PY not found"

# --- the cost arithmetic: printed, never guessed later ----------------------
plan_text() {
  local per_step total part1 resume
  per_step=$(awk -v c="$PROD_CELLS" -v s="$S_PER_CELL_STEP" 'BEGIN{printf "%.4f", c*s}')
  total=$(awk -v n="$PROD_NSTEPS" -v p="$per_step" 'BEGIN{printf "%.0f", n*p}')
  part1=$(awk -v k="$KILL_AT" -v p="$per_step" 'BEGIN{printf "%.0f", k*p}')
  resume=$(awk -v n="$PROD_NSTEPS" -v k="$KILL_AT" -v p="$per_step" \
           'BEGIN{printf "%.0f", (n-k)*p}')
  say "PLAN -- production box $PROD_NX x $PROD_NY x $PROD_NZ = $PROD_CELLS cells," \
      "$PROD_NSTEPS steps (warm 2400 + acc 1350), variant '$VARIANT'"
  say "       measured $S_PER_CELL_STEP s/(cell*step) -> $per_step s/step," \
      "$total s ($(( total / 60 )) min) per solve"
  say "       R: $total s | S part 1: $part1 s (kill at step $KILL_AT of $PROD_NSTEPS)" \
      "| S part 2 (resume): $resume s"
  say "       TOTAL wall clock ~$(( (total + total) / 60 )) min + CMP (seconds)." \
      "Nothing below this line runs anything."
  say "       one pair (e + h, float64) = 6 * $PROD_CELLS * 8 = $PRED_PAIR_BYTES bytes" \
      "= $(( PRED_PAIR_BYTES / 1000000 )) MB (PREDICTED: e and h only)"
  if [ "$MIN_PAIR_MB" -gt 0 ] && [ "$PRED_PAIR_BYTES" -lt $(( MIN_PAIR_MB * 1000000 )) ]; then
    warn "the predicted pair ($(( PRED_PAIR_BYTES / 1000000 )) MB) is UNDER the" \
         "$MIN_PAIR_MB MB gate you asked for, so S will record VOID on that" \
         "assertion unless the real pair is bigger than predicted.  Re-run with" \
         "--min-pair-mb $(( PRED_PAIR_BYTES / 1000000 )) to gate on the real size."
  fi
  say "STAGES"
  for _d in "${STAGE_DESC[@]}"; do say "  $_d"; done
}

if [ "$PLAN" -eq 1 ]; then
  MYID=$$
  plan_text
  exit 0
fi

ckpt_preflight_engine
ckpt_guard_live_solves
ckpt_setup_work temp/ckpt_scale
STATE="$WORK/state.log"
CKPTDIR="$WORK/ckpt"
R_NPZ="$WORK/r.npz"
S_NPZ="$WORK/s.npz"
S1_NPZ="$WORK/s_part1.npz"

_sel_n=0
for _stg in "${ALL_STAGES[@]}"; do
  if selected "$_stg"; then _sel_n=$(( _sel_n + 1 )); fi
done
[ "$_sel_n" -ge 1 ] || die "no stage selected (nothing to do)"

# --- --status: report, do not run -------------------------------------------
if [ "$STATUS" -eq 1 ]; then
  [ -s "$RESULTS" ] && { say "table of record:"; sed 's/^/    /' "$RESULTS"; }
  say "checkpoint dir: $WORK_ABS/ckpt"
  if [ -d "$CKPTDIR" ]; then
    _pairs=$(ckpt_complete_pairs "$CKPTDIR" | tr '\n' ' ')
    _torn=$(ckpt_incomplete_pairs "$CKPTDIR" | tr '\n' ' ')
    say "  complete pairs: ${_pairs:-none}"
    say "  torn pairs:     ${_torn:-none}"
    ckpt_pair_sizes "$CKPTDIR" | sed 's/^/    step /' | \
      awk '{printf "    step %s  npz %d B  json %d B\n", $1, $2, $3}'
  else
    say "  (not created yet)"
  fi
  for _f in "$WORK"/R.log "$WORK"/S1.log "$WORK"/S2.log; do
    [ -f "$_f" ] || continue
    say "  $(basename "$_f"): last line: $(ckpt_last_line "$_f")"
  done
  [ -f "$STATE" ] && { say "state log (last 20):"; tail -n 20 "$STATE" | sed 's/^/    /'; }
  exit 0
fi

cat > "$WORK/run.env" <<EOF
started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
repo=$REPO
host=$(uname -n)
variant=$VARIANT
every=$EVERY keep=$KEEP kill_at=$KILL_AT min_pair_mb=$MIN_PAIR_MB smoke=$SMOKE
pinned_nsub=$NSUB pinned_npml=$NPML pinned_nclean=$NCLEAN
pred_pair_bytes=$PRED_PAIR_BYTES
EOF
ckpt_state "$STATE" "start work=$WORK_ABS variant=$VARIANT every=$EVERY keep=$KEEP kill_at=$KILL_AT"

# --- assertions -------------------------------------------------------------
FAILS=0
ok()  { say "  ok    $*"; }
bad() { say "  FAIL  $*"; FAILS=$(( FAILS + 1 )); }
void() { say "  VOID  $*"; }

banner_field() {   # log "label" -> the value printed after '=' on that line
  awk -v lab="$2" 'index($0, lab) == 1 { v = ""; for (i = 1; i <= NF; i++) if ($i == "=") v = $(i + 1); print v; exit }' "$1"
}
death_step() {     # log -> the last "step N/M" meter value
  awk '/^step [0-9]+\// { l = $0; sub(/^step /, "", l); sub(/\/.*/, "", l); last = l }
       END { print last }' "$1" 2>/dev/null || true
}
resume_step() {    # log -> N from "so the solve continues at step N"
  sed -n 's/.*so the solve continues at step \([0-9][0-9]*\).*/\1/p' "$1" | tail -n 1
}

box_args() {       # -> the boxstudy arguments every stage here shares
  printf '%s\n' --variant "$VARIANT" --n-pml "$NPML" --n-clean "$NCLEAN" --n-sub "$NSUB"
}

# =========================== stage R ========================================
stage_R() {
  local cells nsteps
  say "R: reference solve of the production box, NO checkpointing"
  run_solve "$WORK/R.log" $(box_args) --npz-out "$R_NPZ"
  [ "$SOLVE_RC" -eq 0 ] || { bad "R: boxstudy exited $SOLVE_RC (see $WORK/R.log)"; return; }
  [ -f "$R_NPZ" ] || { bad "R: no dump at $R_NPZ"; return; }
  ok "R: dump written ($(wc -c < "$R_NPZ") B)"

  cells=$(banner_field "$WORK/R.log" "total cells")
  nsteps=$(nsteps_of_log "$WORK/R.log")
  if [ "$SMOKE" -eq 1 ]; then
    ok "R: --smoke, production geometry not required (cells=${cells:-?} steps=${nsteps:-?})"
  elif [ "${cells:-}" = "$PROD_CELLS" ]; then
    ok "R: production geometry: $cells cells == $PROD_NX*$PROD_NY*$PROD_NZ"
  else
    bad "R: banner says ${cells:-<none>} cells, expected $PROD_CELLS;" \
        "this is NOT the production box, so a pass here would mean nothing"
  fi
  if [ "${nsteps:-}" = "$PROD_NSTEPS" ]; then
    ok "R: $nsteps steps == production"
  elif [ "${nsteps:-0}" -gt "$KILL_AT" ] 2>/dev/null; then
    ok "R: $nsteps steps (overridden; still > kill-at $KILL_AT)"
  else
    bad "R: banner says ${nsteps:-<none>} steps, needs > kill-at $KILL_AT"
  fi
  ckpt_state "$STATE" "R done cells=${cells:-?} steps=${nsteps:-?}"
}

# =========================== stage S ========================================
stage_S() {
  local pairs n torn st0 sizes bytes mb death resumed killed
  say "S part 1: same box WITH --ckpt-dir, SIGTERM once a pair >= step $KILL_AT exists"
  rm -rf -- "$CKPTDIR"
  WATCH_DIR="$CKPTDIR"
  KILLED=0
  CKPT_KILL_SIG=TERM CKPT_KILL_GRACE=30 CKPT_HEARTBEAT_S=120 CKPT_STAGE="S part 1" \
    run_solve "$WORK/S1.log" $(box_args) \
      --ckpt-dir "$CKPTDIR" --ckpt-every "$EVERY" --ckpt-keep "$KEEP" \
      --npz-out "$S1_NPZ"
  WATCH_DIR=""

  grep -q 'FRESH run: DISCARDED' "$WORK/S1.log" \
    && ok "S1: the run announced a FRESH start (it owns the directory)" \
    || bad "S1: no 'FRESH run: DISCARDED' line -- was --resume passed by mistake?"

  if [ "$KILLED" -eq 0 ]; then
    bad "S1: never killed (no pair reached step $KILL_AT); see $WORK/S1.log"
    return
  fi
  ok "S1: interrupted after the pair at step >= $KILL_AT (KILLED=$KILLED)"
  [ -f "$S1_NPZ" ] && bad "S1: a killed run still dumped $S1_NPZ" \
                   || ok "S1: no dump from the killed run"

  death=$(death_step "$WORK/S1.log")
  pairs=$(ckpt_complete_pairs "$CKPTDIR")
  n=$(printf '%s\n' "$pairs" | grep -c . || true)
  torn=$(ckpt_incomplete_pairs "$CKPTDIR" | tr '\n' ' ')
  st0=$(printf '%s\n' "$pairs" | tail -n 1)

  if [ -n "${death:-}" ] && [ "$death" -ge "$KILL_AT" ]; then
    ok "S1: died at step $death (>= $KILL_AT, from its own meter)"
  else
    bad "S1: last meter step is ${death:-<none>}, expected >= $KILL_AT"
  fi
  if [ "$n" -le "$KEEP" ]; then
    ok "S1: $n complete pair(s) on disk, keep=$KEEP honoured (steps: $(echo $pairs))"
  else
    bad "S1: $n complete pairs on disk but keep=$KEEP"
  fi
  if [ -z "$torn" ]; then
    ok "S1: no torn pair (every .npz has its manifest)"
  else
    bad "S1: torn pair(s) left by the SIGTERM: $torn"
  fi
  if [ -n "$st0" ] && [ $(( 10#$st0 % EVERY )) -eq 0 ]; then
    ok "S1: newest pair step $st0 is on the $EVERY-step cadence"
  else
    bad "S1: newest pair step '${st0:-<none>}' is not a multiple of $EVERY"
  fi

  sizes=$(ckpt_pair_sizes "$CKPTDIR" | tail -n 1)
  bytes=$(printf '%s' "$sizes" | awk '{print $2 + $3}')
  mb=$(awk -v b="${bytes:-0}" 'BEGIN{printf "%.1f", b / 1000000}')
  say "  S1: newest pair = ${bytes:-0} B ($mb MB: npz + manifest), PREDICTED $(( PRED_PAIR_BYTES / 1000000 )) MB"
  if [ "$MIN_PAIR_MB" -gt 0 ] && [ "${bytes:-0}" -ge $(( MIN_PAIR_MB * 1000000 )) ]; then
    ok "S1: pair size $mb MB clears the $MIN_PAIR_MB MB gate"
  elif [ "$MIN_PAIR_MB" -gt 0 ]; then
    void "S1: pair size $mb MB is UNDER the $MIN_PAIR_MB MB gate;" \
         "the boxes are still compared below, but the size assertion did not run"
  fi

  say "S part 2: --resume from that pair, to the last step"
  KILLED=0
  CKPT_HEARTBEAT_S=120 CKPT_STAGE="S part 2 (resume)" \
    run_solve "$WORK/S2.log" $(box_args) --resume \
      --ckpt-dir "$CKPTDIR" --ckpt-every "$EVERY" --ckpt-keep "$KEEP" \
      --npz-out "$S_NPZ"
  [ "$SOLVE_RC" -eq 0 ] || { bad "S2: resumed run exited $SOLVE_RC (see $WORK/S2.log)"; return; }
  [ -f "$S_NPZ" ] || { bad "S2: no dump at $S_NPZ"; return; }
  ok "S2: resumed run finished and dumped ($(wc -c < "$S_NPZ") B)"

  if grep -q 'no usable checkpoint, starting from step 0' "$WORK/S2.log"; then
    bad "S2: the resume found NO usable checkpoint -- it ran from step 0," \
        "i.e. S2 is a second fresh solve and proves nothing about resuming"
  else
    ok "S2: the resume did NOT restart from step 0"
  fi
  resumed=$(resume_step "$WORK/S2.log")
  if [ -z "${resumed:-}" ]; then
    bad "S2: no 'so the solve continues at step N' line -- cannot say where it resumed"
  elif [ "$resumed" -le 0 ]; then
    bad "S2: resumed at step $resumed"
  else
    ok "S2: resumed at step $resumed"
    [ "$resumed" = "$(( 10#$st0 ))" ] \
      && ok "S2: and that IS the newest complete pair at the kill ($st0)" \
      || bad "S2: resumed at $resumed but the newest complete pair was $st0"
    [ -n "${death:-}" ] && [ "$resumed" -le "$death" ] \
      && ok "S2: resumed at $resumed <= the step the killed run died at ($death)" \
      || bad "S2: resumed at $resumed, past the death step ${death:-<none>}"
    [ "$resumed" -lt 3750 ] || bad "S2: resumed at $resumed, which is not before the end"
  fi
  ckpt_state "$STATE" "S done kill_at=$KILL_AT death=${death:-?} pairs=${n} resumed=${resumed:-?} pair_mb=$mb"
}

# =========================== stage CMP ======================================
stage_CMP() {
  local rc
  [ -f "$R_NPZ" ] || { bad "CMP: $R_NPZ missing (R has not passed here)"; return; }
  [ -f "$S_NPZ" ] || { bad "CMP: $S_NPZ missing (S has not passed here)"; return; }
  say "CMP: comparing $(basename "$R_NPZ") and $(basename "$S_NPZ") per key"
  set +e
  cmp_npz "$R_NPZ" "$S_NPZ"
  rc=$?
  set -e
  case "$rc" in
    0) ok "CMP: $CMP_DETAIL -- resume is BIT-IDENTICAL to the uninterrupted run" ;;
    1) bad "CMP: the arrays DIFFER: $CMP_DETAIL" ;;
    *) bad "CMP: could not compare: $CMP_DETAIL" ;;
  esac
  ckpt_state "$STATE" "CMP rc=$rc ${CMP_DETAIL:-}"
}

# --- run the selection, one stage at a time, from the table of record --------
T0=$SECONDS
for _stg in "${ALL_STAGES[@]}"; do
  selected "$_stg" || continue
  if recorded_pass "$_stg" && ! must_redo "$_stg"; then
    say "skip $_stg (PASS on record; --redo $_stg to force)"
    continue
  fi
  FAILS=0
  _t=$SECONDS
  "stage_$_stg"
  if [ "$FAILS" -eq 0 ]; then
    record "$_stg" PASS "ok, $(( SECONDS - _t )) s"
    say "$_stg PASS ($(( SECONDS - _t )) s)"
  else
    record "$_stg" FAIL "$FAILS assertion(s), $(( SECONDS - _t )) s"
    say "$_stg FAIL ($FAILS assertion(s))"
    say "stopping: the stages after $_stg assume it"
    break
  fi
done

say "elapsed $(( SECONDS - T0 )) s; table of record:"
sed 's/^/    /' "$RESULTS"
ckpt_state "$STATE" "end elapsed=$(( SECONDS - T0 ))s"
awk -F'\t' '$2 == "FAIL" {f = 1} END {exit f}' "$RESULTS" && exit 0 || exit 1
