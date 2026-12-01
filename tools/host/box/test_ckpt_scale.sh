#!/usr/bin/env bash
# =============================================================================
# test_ckpt_scale.sh -- the checkpoint acceptance test at PRODUCTION SCALE.
#
# tools/host/box/test_ckpt_resume.sh proves checkpoint/resume is CORRECT on a
# small box.  This proves it still HOLDS on the box the project actually runs:
#
#   R    a reference solve of the production box, NO checkpointing
#        (MEASURED 1876 s = 31.3 min, first production run 2026-12-01)
#   S    the same box WITH --ckpt-dir, SIGTERMed once a checkpoint at
#        step >= --kill-at exists (grace window, then SIGKILL), then
#        resumed to the end: the resumed run must reach the last step
#        (MEASURED 1701 s = 28.4 min on that run, killed and resumed at step 750)
#   CMP  R's dump vs S's dump, per key .tobytes(): BIT-IDENTICAL
#
# What only this test can catch, and the small box cannot:
#   * the checkpoint PAYLOAD at production size.  One pair is 122.1 MB, and
#     that is PREDICTED from the array layout (ckpt_pair_predict below) and
#     checked to the BYTE against a pair measured at the small box.  e + h are
#     only 42.9 MB of it: 79.0 MB is per-station plane_* and budget.pEx/pHx
#     state (406 stations x a 2D slice each).  --ckpt-keep 2 therefore holds
#     ~244 MB, and a save that fsyncs that inside the step loop is a stall the
#     small box never feels;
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
# COST.  THREE anchors, and the MIDDLE one is MEASURED at this geometry on this
# host.  The two outer rates stay as a BRACKET, because the per-cell-step rate is
# not a constant -- it carries the Krylov iteration count, which grows with the
# box:
#   lower  3.4681e-07 s/(cell*step)  the large-run anchor
#   MEAS   5.18e-07   s/(cell*step)  THE FIRST PRODUCTION RUN HERE, 2026-12-01:
#                                    0.45 s/step read off the run's own meter
#                                    (25 steps per ~11 s).  The WALL CLOCK of
#                                    that run was higher, so plan with THAT:
#                                      R 1876 s = 31.3 min (0.50 s/step, no ckpt)
#                                      S 1701 s = 28.4 min (0.45 s/step, kill 750)
#                                      R + S + CMP = 3577 s = 59.6 min
#   upper  7.396e-07  s/(cell*step)  measured on the small box (805.4 s for
#                                    1.089e9 cell-steps) -- an UPPER bound,
#                                    because per-step overhead is amortised
#                                    over few cells there
#   871200 cells * 3750 steps -> 0.30-0.64 s/step from the bracket -> 19-40 min
#   per solve, 38-81 min for R + S plus CMP; the measured run came in at 3577 s.
#   The measured anchor is for variant base and NO --pec-walls only: it is STILL
#   NOT KNOWN for --n-sub 12 (4x the cells, and nothing has been timed there).
#   --plan prints all of this and runs NOTHING.
#
# MEASURED SO FAR (first production run, 2026-12-01, temp/ckpt_scale/prod1,
# variant base, no --pec-walls, 440x60x33 = 871200 cells, 3750 steps):
#   * R PASS in 1876 s -> r.npz;  S PASS in 1701 s -> s.npz.  The SIGTERM landed
#     at step 750 and the resume landed on EXACTLY step 750 -- the newest
#     complete pair, not one step off in either direction;
#   * CMP PASS: 28 keys bit-identical (6 of them scalars), so at production size
#     the resumed run reproduces the uninterrupted one byte for byte;
#   * one dump is EXACTLY 79011051 B (MEAS_DUMP_BYTES): r.npz and s.npz are both
#     exactly that, so the constant is now CONFIRMED against the files on disk,
#     not just quoted;
#   * one checkpoint pair came out 122106268 B (npz 122105105 + manifest 1163)
#     against PRED_PAIR_BYTES 122105886 B -- +382 B, +0.0003 % -- so the SIZE
#     model is CONFIRMED at production geometry too, not only at the small box.
#   Still NOT measured: --n-sub 12, --pec-walls, a second host, and a torn write
#   (none occurred, which is good news and not evidence).
#
# SIZE GATE.  S1 holds the measured pair to the predicted one within +/-3 %.
# That is a CONSISTENCY check on the state's composition -- a truncated or
# half-written pair, or a state that started checkpointing a new array, shows
# up there -- not a size ambition.  A miss records VOID, never FAIL, because
# CMP alone proves the resume.  --min-pair-mb adds an optional floor (default 0).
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

# --- the box: boxstudy OWNS it, this file only states the EXPECTATION ---------
# None of this is a KNOB.  box_args() passes `--variant $VARIANT` and nothing
# else, so the box is whatever boxstudy's _GEOM pre-registers for that variant
# (base: n_strip 12, n_pml 6, n_clean 18, n_sub 6, n_air 27, n_top 0).  These
# counts are what that box MUST resolve to, and ckpt_geom_guard() below asks
# boxstudy ITSELF for the resolved numbers BEFORE any solve starts: a wrong
# geometry is refused in ~4 s instead of after a 1876 s solve.  That is the
# bug this block used to hide -- the header said "nothing typed twice" while
# stage R/S ran base + `--n-pml 2 --n-clean 4`, i.e. ny=24 = 348480 cells (and
# 290400 with --pec-walls on top), and called it production.
PROD_NX=440                                           # nx = n_pml+n_ref+n_line
PROD_NY=60                                            # 2*6 + 12 + 2*18
PROD_NZ=33                                            # n_sub 6 + n_air 27 + 0
PROD_CELLS=$(( PROD_NX * PROD_NY * PROD_NZ ))          # 871200
PROD_NSTEPS=3750
PROD_NWARM=2400                                       # warm-up (boxstudy WARM)
PROD_NACC=$(( PROD_NSTEPS - PROD_NWARM ))              # 1350 accumulation steps
PROD_NST=406                                          # n_stations (x cells 18..423)
S_PER_CELL_STEP_LO=0.00000034681                      # large-run anchor, LOWER
S_PER_CELL_STEP_HI=0.00000073960                      # small-box measured, UPPER
# The MEASURED anchor (first production run on this host, see the header).  The
# meter's own figure is 0.45 s/step = 5.18e-7 s/(cell*step); the wall clock of
# the same pair of solves was higher, so the WALL number is what a plan should
# use and this rate is the anchor the two outer rates are compared against.
S_PER_CELL_STEP_MEAS=0.000000518                      # measured here, ANCHOR
MEAS_R_SECONDS=1876                                   # measured wall clock, R
MEAS_S_SECONDS=1701                                   # measured wall clock, S
MEAS_TOTAL_SECONDS=3577                               # measured R + S + CMP
MEAS_RESUME_STEP=750                                  # step the resume landed on

# --- what one checkpoint pair WEIGHS: PREDICTED from the layout, not guessed --
# The pair is the npz plus its .json manifest.  np.savez writes ZIP_STORED
# (compress_type 0 on every member of the real files), so the npz is the SUM of
# the arrays' nbytes plus a ZIP container overhead that depends only on the key
# set -- never on the numbers stored.  The size is therefore a geometry
# calculation, and this model is checked to the BYTE against a pair on disk:
#   temp/ckpt_test/20261201T130949Z/ckpt_t2a/box_base_pml2_nc4_pec-step00003750
#   (440x20x33 = 290400 cells, n_stations 406, 3750 steps, 1350 budget rows):
#   npz 41458705 + manifest 781 = 41459486 B, model -> 41459486 B (delta 0).
#   The sibling at step 3725 has 25 fewer budget rows and is 25 * 72 = 1800 B
#   smaller; the model reproduces that too (41457686 B).
# Per-key shapes, read off that file:
#   e / h            8 B per element, on the e- and h-staggered grids
#   plane_ey/hz      complex128 (n_st, ny, nz+1)   plane_ez/hy (n_st, ny+1, nz)
#   budget.pEx       complex128 (n_st, ny+1, nz+1)  budget.pHx (n_st, ny, nz)
#   budget.rows      float64 (n_rows, 8) + budget.rows_step int64 (n_rows,),
#                    one row per ACCUMULATION step (n_rows = steps - warm)
#   acc / half_acc   complex128 (1, 2*n_st+3) each, + 2 int64 n_samples
#   modal_*          complex128 (1, ny, nz+1) and (1, ny+1, nz), four of them
#   fingerprint      256 B (<U64);  other budget names/scalars 1097 B measured
#   ZIP overhead     7936 B (measured; the same key set every time)
#   manifest         781 B (measured; the key set and the step's digit count)
# At production this gives 122.1 MB, NOT the e + h only figure of
# 6 * cells * 8 = 41817600 B (41.8 MB) and nothing like "~42 MB": two thirds of
# a pair is per-station plane and flux-budget state.
PAIR_ZIP_OVERHEAD=7936
PAIR_MANIFEST_BYTES=781
PAIR_MISC_BYTES=1097          # budget.buck*/cum*/scalars/flags/n, measured
PAIR_FINGERPRINT_BYTES=256
BUDGET_TERMS=8                # columns of budget.rows (trackA_energy._TERMS)

# the one measured pair this model is validated against (see above)
MEAS_PAIR_NX=440
MEAS_PAIR_NY=20
MEAS_PAIR_NZ=33
MEAS_PAIR_NST=406
MEAS_PAIR_ROWS=1350
MEAS_PAIR_BYTES=41459486      # npz 41458705 + manifest 781, step 3750
# one production dump (r.npz / s.npz), MEASURED at this geometry -- the dump's
# own layout is not modelled here, so this is quoted, not derived
MEAS_DUMP_BYTES=79011051

# ckpt_pair_predict NX NY NZ N_STATIONS N_ROWS -> sets the PRED_* globals.
#   N_ROWS is the number of published budget rows, i.e. steps - warm-up.
ckpt_pair_predict() {
  local nx=$1 ny=$2 nz=$3 nst=$4 nrow=$5
  local n_ex n_ey n_ez h_x h_y h_z
  n_ex=$(( nx * (ny + 1) * (nz + 1) ))         # e staggering:  nx, ny+1, nz+1
  n_ey=$(( (nx + 1) * ny * (nz + 1) ))
  n_ez=$(( (nx + 1) * (ny + 1) * nz ))
  h_x=$(( (nx + 1) * ny * nz ))                # h is staggered the other way
  h_y=$(( nx * (ny + 1) * nz ))
  h_z=$(( nx * ny * (nz + 1) ))
  PRED_EH_BYTES=$(( 8 * (n_ex + n_ey + n_ez + h_x + h_y + h_z) ))
  PRED_PLANE_BYTES=$(( 16 * nst * ( 2 * ny * (nz + 1) + 2 * (ny + 1) * nz ) ))
  PRED_FLUX_BYTES=$(( 16 * nst * ( (ny + 1) * (nz + 1) + ny * nz ) ))
  PRED_ROWS_BYTES=$(( nrow * (BUDGET_TERMS * 8 + 8) ))
  # 4 x modal_* (32 B each element) + acc/half_acc (32 B per element, 2*nst+3
  # elements each, plus 2 int64) + fingerprint + the measured budget scalars
  PRED_OTHER_BYTES=$(( 32 * ( ny * (nz + 1) + (ny + 1) * nz ) \
                     + 32 * (2 * nst + 3) + 16 \
                     + PAIR_FINGERPRINT_BYTES + PAIR_MISC_BYTES ))
  PRED_NPZ_BYTES=$(( PRED_EH_BYTES + PRED_PLANE_BYTES + PRED_FLUX_BYTES \
                     + PRED_ROWS_BYTES + PRED_OTHER_BYTES + PAIR_ZIP_OVERHEAD ))
  PRED_PAIR_BYTES=$(( PRED_NPZ_BYTES + PAIR_MANIFEST_BYTES ))
}
ckpt_pair_predict "$PROD_NX" "$PROD_NY" "$PROD_NZ" "$PROD_NST" "$PROD_NACC"
PAIR_TOL_PCT=3                # S1: the measured pair must sit within this % of it

VARIANT=${CKPT_VARIANT:-base}
PY=${PYTHON:-python3}
# CKPT_NPML / CKPT_NCLEAN / CKPT_NSUB are GONE, and naming them in a refusal is
# the only honest way to retire them: a silently-ignored CKPT_NPML=2 would look
# like it shaped the box while the run used boxstudy's own counts.
for _dead in CKPT_NPML CKPT_NCLEAN CKPT_NSUB; do
  [ -z "${!_dead:-}" ] || die "$_dead is no longer read: the box comes from" \
    "boxstudy's own _GEOM[$VARIANT] and box_args() passes --variant only, so" \
    "setting it would silently do NOTHING.  Unset it, and either pick a" \
    "pre-registered box with CKPT_VARIANT or change the expectation block above."
done
unset _dead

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
MIN_PAIR_MB=0         # optional floor on one pair; 0 = off (see PAIR_TOL_PCT)
SOLVE_RC=0
SOLVE_PID=0
KILLED=0
LAST_PRINTED=0
WATCH_DIR=""
SOLVE_TIMEOUT=0
SOLVE_MAX=${CKPT_MAX_SECONDS:-7200}    # two production solves fit inside this

ALL_STAGES=(R S CMP)
STAGE_DESC=(
  "R    reference: production box, NO checkpointing -> r.npz (measured 1876 s)"
  "S    same box with --ckpt-dir, SIGTERM at step >= --kill-at, then --resume -> s.npz (measured 1701 s at kill 750)"
  "CMP  cmp_npz r.npz s.npz: every key bit-identical (0 s on the measured run)"
)

usage() {
  # print the header comment ONLY, up to the first executable line: a hard
  # line range used to leak `set -euo pipefail` into the banner whenever the
  # header grew past it.
  awk 'NR == 1 { next } /^set -euo pipefail/ { exit } { print }' \
    "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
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
  --min-pair-mb N    optional floor on one pair, default 0 = off (the real
                     gate is the +/-3 % check against the predicted size)
  --plan             print the cost arithmetic and exit; runs NOTHING
  --smoke            do not require the production geometry (small-box dry run)
  --status           print what this work dir already holds, then exit
  --list             print the stages and exit
  -h, --help         this text
EOF
}

# --- arguments ---------------------------------------------------------------
# --stages/--redo APPEND, so `--stages R --stages S` is `--stages R,S`.  The old
# assignment OVERWROTE: every stage but the last silently vanished from the
# selection, which reads as "the test passed" when one stage ran.
while [ $# -gt 0 ]; do
  case "$1" in
    --work)        WORK=${2:?--work needs a path}; shift 2 ;;
    --reuse)       REUSE=1; shift ;;
    --force)       FORCE=1; shift ;;
    --smoke)       SMOKE=1; shift ;;
    --plan)        PLAN=1; shift ;;
    --status)      STATUS=1; shift ;;
    --stages)      _arg=${2:?--stages needs a list}
                   STAGES_SEL=${STAGES_SEL:+$STAGES_SEL,}$_arg; shift 2 ;;
    --redo)        _arg=${2:?--redo needs a list}
                   REDO_SEL=${REDO_SEL:+$REDO_SEL,}$_arg; shift 2 ;;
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
mb1()  { awk -v b="$1" 'BEGIN{ printf "%.1f", b / 1000000 }'; }   # bytes -> MB
min1() { awk -v s="$1" 'BEGIN{ printf "%.1f", s / 60 }'; }       # seconds -> min

plan_text() {
  local ps_lo ps_hi t_lo t_hi rs_lo rs_hi part1_lo resume_lo ps_meas t_meas
  local disk sc_pred sc_delta rung pair_mb

  # The size model checks ITSELF first: run the same ckpt_pair_predict the S1
  # gate runs, at the geometry of the pair measured on disk, and report how far
  # the arithmetic lands from the real bytes.  A wrong constant then shows up
  # here, in a second, instead of as a puzzling VOID 40 minutes into a solve.
  ckpt_pair_predict "$MEAS_PAIR_NX" "$MEAS_PAIR_NY" "$MEAS_PAIR_NZ" \
                    "$MEAS_PAIR_NST" "$MEAS_PAIR_ROWS"
  sc_pred=$PRED_PAIR_BYTES
  sc_delta=$(( sc_pred - MEAS_PAIR_BYTES ))
  ckpt_pair_predict "$PROD_NX" "$PROD_NY" "$PROD_NZ" "$PROD_NST" "$PROD_NACC"
  pair_mb=$(mb1 "$PRED_PAIR_BYTES")

  ps_lo=$(awk -v c="$PROD_CELLS" -v s="$S_PER_CELL_STEP_LO" 'BEGIN{printf "%.4f", c*s}')
  ps_hi=$(awk -v c="$PROD_CELLS" -v s="$S_PER_CELL_STEP_HI" 'BEGIN{printf "%.4f", c*s}')
  t_lo=$(awk -v n="$PROD_NSTEPS" -v p="$ps_lo" 'BEGIN{printf "%.0f", n*p}')
  t_hi=$(awk -v n="$PROD_NSTEPS" -v p="$ps_hi" 'BEGIN{printf "%.0f", n*p}')
  ps_meas=$(awk -v c="$PROD_CELLS" -v s="$S_PER_CELL_STEP_MEAS" 'BEGIN{printf "%.4f", c*s}')
  t_meas=$(awk -v n="$PROD_NSTEPS" -v p="$ps_meas" 'BEGIN{printf "%.0f", n*p}')
  rs_lo=$(( 2 * t_lo ))      # R and S are each a full solve
  rs_hi=$(( 2 * t_hi ))
  part1_lo=$(awk -v k="$KILL_AT" -v p="$ps_lo" 'BEGIN{printf "%.0f", k*p}')
  resume_lo=$(awk -v n="$PROD_NSTEPS" -v k="$KILL_AT" -v p="$ps_lo" \
              'BEGIN{printf "%.0f", (n-k)*p}')

  say "PLAN -- production box $PROD_NX x $PROD_NY x $PROD_NZ = $PROD_CELLS cells," \
      "$PROD_NSTEPS steps (warm $PROD_NWARM + acc $PROD_NACC), variant '$VARIANT'" \
      "(boxstudy resolves it before stage R: ckpt_geom_guard)"

  say "COST -- three anchors, and the MIDDLE one is MEASURED at this geometry on"
  say "        this host (2026-12-01).  The per-cell-step rate is not a constant:"
  say "        it contains the Krylov iteration count, which grows with the box, so"
  say "        the outer two stay a BRACKET and the measured line is the one to"
  say "        plan with:"
  say "          lower  $S_PER_CELL_STEP_LO s/(cell*step)  large-run anchor"
  say "          MEAS   $S_PER_CELL_STEP_MEAS s/(cell*step)  FIRST production run here"
  say "                 $ps_meas s/step from the run's own meter = $t_meas s for"
  say "                 $PROD_NSTEPS steps (25 steps per ~11 s at the top of the run)"
  say "          upper  $S_PER_CELL_STEP_HI s/(cell*step)  measured small box"
  say "                                             (805.4 s over 1.089e9 cell-steps)"
  say "        bracket: $ps_lo-$ps_hi s per step -> one solve = $t_lo-$t_hi s ="
  say "                 $(min1 "$t_lo")-$(min1 "$t_hi") min.  The measured rate is inside it."
  say "        MEASURED on this host, and the meter reads ~10 % LOW here -- use the"
  say "        WALL CLOCK:"
  say "          R $MEAS_R_SECONDS s = $(min1 "$MEAS_R_SECONDS") min (0.50 s/step, no checkpointing)"
  say "          S $MEAS_S_SECONDS s = $(min1 "$MEAS_S_SECONDS") min (SIGTERM at step $MEAS_RESUME_STEP, resumed from"
  say "            there: 330.1 s to the kill + 1367.1 s of resume, each read off"
  say "            the stage log's own meter)"
  say "          R + S + CMP = $MEAS_TOTAL_SECONDS s = $(min1 "$MEAS_TOTAL_SECONDS") min for the whole test."
  say "        NOT KNOWN for --n-sub 12: nothing has been timed at that size, and"
  say "        this rate was measured at $PROD_CELLS cells."
  say "        Bracket for S alone, cut at step $KILL_AT of $PROD_NSTEPS (lower rate):"
  say "          part 1 ~$part1_lo s, resume ~$resume_lo s; measured 330 s + 1367 s"
  say "          at kill $MEAS_RESUME_STEP."
  say "        Nothing below this line runs anything."

  say "SIZE -- one checkpoint pair (npz + .json manifest), predicted from the array"
  say "        layout, ZIP overhead included.  np.savez writes ZIP_STORED here, so"
  say "        the npz is the SUM of the arrays' nbytes: pure arithmetic, no"
  say "        compression estimate involved.  Per key group at this geometry:"
  say "          e + h                $(mb1 "$PRED_EH_BYTES") MB  ($PRED_EH_BYTES B)"
  say "          plane_ey/hz/ez/hy    $(mb1 "$PRED_PLANE_BYTES") MB  ($PRED_PLANE_BYTES B)"
  say "          budget.pEx/pHx       $(mb1 "$PRED_FLUX_BYTES") MB  ($PRED_FLUX_BYTES B)"
  say "          budget.rows(+_step)  $(mb1 "$PRED_ROWS_BYTES") MB  ($PRED_ROWS_BYTES B)"
  say "          acc/modal/misc/zip   $(mb1 "$PRED_OTHER_BYTES") MB  ($PRED_OTHER_BYTES B)"
  say "          TOTAL                $pair_mb MB  ($PRED_PAIR_BYTES B)"
  say "        e + h alone is only $(mb1 "$PRED_EH_BYTES") MB of that; the rest is"
  say "        per-station plane and flux-budget state at n_stations $PROD_NST."

  disk=$(( KEEP * PRED_PAIR_BYTES + 2 * MEAS_DUMP_BYTES ))
  say "DISK -- one dump (r.npz or s.npz) is EXACTLY $MEAS_DUMP_BYTES B ($(mb1 "$MEAS_DUMP_BYTES") MB):"
  say "        CONFIRMED on the first production run -- r.npz and s.npz on disk are"
  say "        both exactly that many bytes.  Not derived: the dump's layout is not"
  say "        modelled here.  Footprint with --keep $KEEP plus both dumps for CMP:"
  say "        $KEEP x $pair_mb + 2 x $(mb1 "$MEAS_DUMP_BYTES") = ~$(mb1 "$disk") MB in the work dir."

  # the --n-sub 12 what-if, from the same function: every count scales by 12/6
  ckpt_pair_predict 880 120 66 811 2700
  rung=$PRED_PAIR_BYTES
  ckpt_pair_predict "$PROD_NX" "$PROD_NY" "$PROD_NZ" "$PROD_NST" "$PROD_NACC"
  say "LADDER -- the same function, three geometries (MB per pair):"
  say "          440 x  20 x 33  n_st 406  1350 rows   $(mb1 "$MEAS_PAIR_BYTES") MB  <- the box this is measured on"
  say "          $PROD_NX x  $PROD_NY x $PROD_NZ  n_st $PROD_NST  $PROD_NACC rows   $pair_mb MB  <- production, what S1 checks"
  say "          880 x 120 x 66  n_st 811  2700 rows   $(mb1 "$rung") MB  <- --n-sub 12, see below"
  say "        --n-sub 12 doubles every count (n_stations 811, 2700 accumulation"
  say "        steps) at variant '$VARIANT' with NO --n-pml/--n-clean override (the"
  say "        box _GEOM[$VARIANT] pre-registers), so a pair"
  say "        there is ~$(mb1 "$rung") MB -- $(awk -v a="$rung" -v b="$PRED_PAIR_BYTES" \
      'BEGIN{ printf "%.1f", a / b }')x this one -- and"
  say "        the RATE above was measured at $PROD_CELLS cells, not at that size.  A"
  say "        pass on THIS box is evidence about THAT box, not about --n-sub 12."

  say "CHECK -- the size model against the pair on disk: predicted $sc_pred B," \
      "measured $MEAS_PAIR_BYTES B, delta $sc_delta B."

  say "GATE -- S1 measures the newest pair and holds it to +/-$PAIR_TOL_PCT % of the"
  say "        $PRED_PAIR_BYTES B above.  That is a CONSISTENCY check on the payload's"
  say "        composition (a truncated or half-written pair, or an array set that"
  say "        changed under the model), not a size ambition.  Outside the window is"
  say "        VOID, never FAIL: CMP still proves the resume.  --min-pair-mb is an"
  say "        optional floor on top, default 0 = off."
  if [ "$MIN_PAIR_MB" -gt 0 ] && [ "$PRED_PAIR_BYTES" -lt $(( MIN_PAIR_MB * 1000000 )) ]; then
    warn "the floor you asked for ($MIN_PAIR_MB MB) is ABOVE the predicted pair" \
         "($pair_mb MB), so S will record VOID on that assertion unless the real" \
         "pair comes out bigger than predicted.  Re-run with --min-pair-mb" \
         "$(( PRED_PAIR_BYTES / 1000000 )) to floor it at the prediction instead."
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
    ckpt_pair_sizes "$CKPTDIR" | \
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
box_source=boxstudy_GEOM_$VARIANT     # PROD_* above is the EXPECTATION only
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
  # --variant and NOTHING else.  A geometry flag here is what made "production
  # scale" run a 348480-cell box; ckpt_geom_guard() refuses one outright.
  printf '%s\n' --variant "$VARIANT"
}

# --- geometry pre-check: ask boxstudy, never trust a comment ------------------
# The argv the stages use is box_args(), so the box is whatever _GEOM pre-
# registers.  This runs boxstudy's OWN parser, its OWN args->globals mapping and
# its OWN _resolve() on that exact argv, then compares with the expectation
# block at the top.  Measured cost: 3.6 s to import, 0.00 s to resolve -- against
# 1876 s for the solve it refuses.  Probe exit: 0 = it IS the box, 1 = a
# different box, 2 = the argv carries a geometry knob at all.
ckpt_geom_guard() {   # ($@ = the argv the stages pass to boxstudy)
  local out rc=0
  out=$(
    "$PY" - "$(dirname -- "$BS")" "$PROD_NX" "$PROD_NY" "$PROD_NZ" \
          "$PROD_CELLS" "$PROD_NSTEPS" "$PROD_NST" "$@" 2>&1 <<'PY'
import sys
boxdir = sys.argv[1]
e_nx, e_ny, e_nz, e_cells, e_steps, e_nst = (int(v) for v in sys.argv[2:8])
argv = sys.argv[8:]
sys.path.insert(0, boxdir)
import boxstudy as B                    # noqa: E402 -- path set just above
a = B._parser().parse_args(argv)        # boxstudy's defaults, not this file's
carried = []                            # 1) no geometry knob in the argv
if a.strip_cells != 12:
    carried.append("--strip-cells %d" % a.strip_cells)
if a.n_pml != 6:
    carried.append("--n-pml %d" % a.n_pml)
for _nm, _v in (("--n-clean", a.n_clean), ("--n-sub", a.n_sub),
                ("--eps-r", a.eps_r), ("--fill-eps", a.fill_eps)):
    if _v is not None:
        carried.append("%s %s" % (_nm, _v))
if a.n_guard != 0:
    carried.append("--n-guard %d" % a.n_guard)
if a.pec_walls:
    carried.append("--pec-walls")
if a.smoke:
    carried.append("--smoke")
print("[geom] argv: %s" % (" ".join(argv) or "(none)"))
if carried:
    print("[geom] REFUSED: the stages would pass %s.  A geometry flag makes the"
          " production claim depend on the flag -- which is how 440x60x33"
          " silently became 440x24x33.  The box must come from _GEOM[%r] and be"
          " CHECKED.  Nothing has been solved."
          % (" ".join(carried), a.variant or "base"))
    sys.exit(2)
# 2) main()'s args->globals mapping, verbatim (boxstudy.py:1388-1396)
B._STRIP_CLI = int(a.strip_cells)
B._PML_CLI = int(a.n_pml)
B._PEC_CLI = bool(a.pec_walls)
B._NCLEAN_CLI = None if a.n_clean is None else int(a.n_clean)
B._NSUB_CLI = None if a.n_sub is None else int(a.n_sub)
r = B._resolve(a.variant, smoke=False)  # the REAL box, never the smoke line
steps = r["warm"] + int(a.n_guard) + r["acc"]
got = (r["nx"], r["ny"], r["nz"], r["total_cells"], steps, r["n_stations"])
exp = (e_nx, e_ny, e_nz, e_cells, e_steps, e_nst)
print("[geom] variant %r resolves nx=%d ny=%d nz=%d = %d cells, %d steps"
      " (warm %d + acc %d), n_stations %d"
      % (r["variant"], r["nx"], r["ny"], r["nz"], r["total_cells"], steps,
         r["warm"], r["acc"], r["n_stations"]))
diff = ", ".join("%s %d (expected %d)" % (l, g, e) for l, g, e in
                 zip(("nx", "ny", "nz", "cells", "steps", "n_stations"),
                     got, exp) if g != e)
if diff:
    print("[geom] REFUSED: variant %r is a DIFFERENT box: %s.  R/S would spend"
          " 1876 s producing evidence about the wrong geometry, so nothing"
          " is started.  Set the expectation block to the box you mean, or run"
          " that variant with boxstudy directly." % (r["variant"], diff))
    sys.exit(1)
print("[geom] OK: this is the box the stages assert.")
PY
  ) || rc=$?
  printf '%s\n' "$out" | sed 's/^/  /'
  if [ "$SMOKE" -eq 1 ]; then
    void "geometry: reported above, NOT required (--smoke), so this run is not" \
         "evidence about the $PROD_CELLS-cell box (probe exit $rc)"
    return 0
  fi
  [ "$rc" -eq 0 ] || die "geometry pre-check refused (probe exit $rc): no" \
    "solve was started, and none will be until the box above is the box the" \
    "expectation block names."
  ok "geometry: boxstudy resolves the production box (guard exit 0)"
}

ckpt_geom_guard $(box_args)

# =========================== stage R ========================================
stage_R() {
  local cells nsteps
  say "R: reference solve of the production box, NO checkpointing (measured 1876 s)"
  run_solve "$WORK/R.log" $(box_args) --npz-out "$R_NPZ"
  [ "$SOLVE_RC" -eq 0 ] || { bad "R: boxstudy exited $SOLVE_RC (see $WORK/R.log)"; return; }
  [ -f "$R_NPZ" ] || { bad "R: no dump at $R_NPZ"; return; }
  ok "R: dump written ($(wc -c < "$R_NPZ") B)"

  cells=$(banner_field "$WORK/R.log" "total cells")
  nsteps=$(nsteps_of_log "$WORK/R.log")
  if [ "$SMOKE" -eq 1 ]; then
    void "R: --smoke: the box is ${cells:-?} cells / ${nsteps:-?} steps and the" \
         "production-geometry claim is NOT checked in this mode, so this run is" \
         "not evidence about the $PROD_CELLS-cell box"
  elif [ "${cells:-}" = "$PROD_CELLS" ]; then
    ok "R: production geometry, from the run's OWN banner: $cells cells ==" \
       "$PROD_NX*$PROD_NY*$PROD_NZ (a second check: ckpt_geom_guard already" \
       "resolved this before the solve)"
  else
    bad "R: banner says ${cells:-<none>} cells, expected $PROD_CELLS;" \
        "ckpt_geom_guard passed on the same argv, so the banner and the guard" \
        "DISAGREE -- trust neither until that is explained"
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
  local pairs n torn st0 sizes bytes mb delta dpct death resumed killed lo hi
  say "S part 1: same box WITH --ckpt-dir, SIGTERM once a pair >= step $KILL_AT exists"
  say "          (measured: 1701 s for the whole stage, 330 s of it up to the kill)"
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
  mb=$(mb1 "${bytes:-0}")
  lo=$(( PRED_PAIR_BYTES * (100 - PAIR_TOL_PCT) / 100 ))
  hi=$(( PRED_PAIR_BYTES * (100 + PAIR_TOL_PCT) / 100 ))
  delta=$(( ${bytes:-0} - PRED_PAIR_BYTES ))
  dpct=$(awk -v d="$delta" -v p="$PRED_PAIR_BYTES" 'BEGIN{ printf "%+.2f", 100 * d / p }')
  say "  S1: newest pair ${bytes:-0} B ($mb MB: npz + manifest); predicted from the" \
      "geometry $PRED_PAIR_BYTES B ($(mb1 "$PRED_PAIR_BYTES") MB) -> delta $delta B" \
      "($dpct %), window $lo-$hi B (+/-$PAIR_TOL_PCT %)"
  if [ "$MIN_PAIR_MB" -gt 0 ] && [ "${bytes:-0}" -ge $(( MIN_PAIR_MB * 1000000 )) ]; then
    ok "S1: pair size $mb MB clears the $MIN_PAIR_MB MB floor you asked for"
  elif [ "$MIN_PAIR_MB" -gt 0 ]; then
    void "S1: pair size $mb MB is UNDER the $MIN_PAIR_MB MB floor you asked for;" \
         "the boxes are still compared below, but the size assertion did not run"
  fi
  # A CONSISTENCY check on the payload's composition, not a size ambition.  The
  # prediction is exact arithmetic over the array set (ZIP_STORED, so no
  # compression guess is buried in it), which leaves few ways to miss it: a pair
  # that is truncated or half-written, or a payload whose array set changed under
  # the model.  Both are worth knowing before the resume, and neither makes the
  # checkpoint test a failure: a stale model forfeits the SIZE assertion, not the
  # resume, and CMP proves the resume on its own.  Hence VOID, never FAIL.
  if [ "${bytes:-0}" -ge "$lo" ] && [ "${bytes:-0}" -le "$hi" ]; then
    ok "S1: pair $bytes B is within +/-$PAIR_TOL_PCT % of the predicted" \
       "$PRED_PAIR_BYTES B ($delta B, $dpct %): the payload has the composition the model expects"
  else
    void "S1: pair $bytes B is OUTSIDE +/-$PAIR_TOL_PCT % of the predicted" \
         "$PRED_PAIR_BYTES B ($delta B, $dpct %; window $lo-$hi B): the payload does not" \
         "have the composition the model expects -- truncated, half-written, or a" \
         "different array set; the boxes are still compared below"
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
    [ "$resumed" -lt "$PROD_NSTEPS" ] \
      || bad "S2: resumed at $resumed, which is not before the end ($PROD_NSTEPS steps)"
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
