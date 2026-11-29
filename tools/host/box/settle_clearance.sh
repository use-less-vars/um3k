#!/usr/bin/env bash
# =============================================================================
# settle_clearance.sh -- does the SETTLING GUARD remove the LATERAL-CLEARANCE
#                        requirement?  A clearance ladder, guarded, PEC walls.
# =============================================================================
#
# THE QUESTION.  A lateral-clearance series (nc18/24/30/36, i.e. 4.8 / 6.4 / 8.0 /
# 9.6 mm per side) is quoted as beta/k0 excesses of
#   +6256.4 / +2032.5 / +780.0 / +435.4 ppm
# and read as a clearance effect that falls as the domain grows.  Two things about
# those four numbers, because an earlier revision of this header got both wrong:
#
#   * THEY ARE NOT THIS SCRIPT'S ESTIMATOR.  They are flux_est.py's CE2 ppm: the
#     forward/backward TWO-WAVE variable-projection fit of the FLUX-WEIGHTED
#     reciprocity amplitude a_RX (flux_est.fit(two=True), out["ppm2"] =
#     (beta2/k0 - 1)*1e6), read on x >= 20 mm (349 stations), on the PML box
#     (ny = 24 + 2*n_clean = 60/72/84/96).  settle_reduce.py reads a different
#     amplitude (tem_project's projection), over a different window (its default
#     x = 68.533..104.800 mm, 137 stations) with a different fit, on a PEC box
#     (ny = 12 + 2*n_clean = 48/60/72/84).  The two ppm scales are NOT
#     interchangeable and are never subtracted from each other in this script.
#   * THEY WERE UNGUARDED: the accumulation window opened at exactly n = warm,
#     where the turn-on ramp has only just completed at the port and is still
#     running at every station lagged behind it (emfit/studies.py,
#     ramp = min(1, (n+1)/n_warm)).
#
# The like-for-like measure of the guard is settle_guard.sh's own nc18 pair, both
# read by settle_reduce.py on the SAME PEC box (ny 48, --strip 18 30):
#   unguarded  -347.810 ppm   TEM tag=g0r    (temp/box_width/settle_guard_reduce.txt)
#   guarded    +28.672 ppm    TEM tag=g1350  (same file; alpha_lin 0.001430 Np/m,
#                                            amp_taper 0.090045 %, deficit 0.180008 %,
#                                            dump temp/box_width/dump_box_base_pec_g1350.npz)
#   delta      +376.5 ppm
# So the guard is worth ~377 ppm on this estimator at 4.8 mm -- not the ~6228 ppm
# the old header implied by pairing one estimator's guarded value with another
# estimator's unguarded MAGNITUDE.  If the same guard does the same thing at
# 6.4 / 8.0 / 9.6 mm, the "clearance floor" was never clearance: the cheap narrow
# box is usable as soon as the record is settled, and the wide, expensive boxes are
# not needed.  That is the whole purpose of this script -- and the verdict block
# below is written so that only same-estimator numbers can decide anything.
#
# WHAT IT RUNS.  One row per rung, identical but for --n-clean:
#
#   python3 tools/host/box/boxstudy.py --variant base \
#       --strip-cells 12 --n-pml 6 --n-clean <NC> --pec-walls \
#       --n-guard <GUARD> --npz-out temp/box_width/clearance/dump_box_clear_nc<NC>_g<GUARD>.npz
#
#   python3 tools/host/box/settle_reduce.py --warm 2400 --acc 1350 --tag nc<NC> \
#       --ny <NY> --nz 33 --k-strip 6 --strip <J0> <J1> <that dump>
#
# Held: strip 12 cells, n_pml 6, nz 33, nx 440, warm 2400, acc 1350, and the
# guard.  ONLY n_clean moves.  acc is held at 1350 because it is exactly 4.000000
# RF periods (f*dt*acc = 4.000000), so the phasor sits on an integer DFT bin and
# every row is read on the same tone; the guard is held at 1350 because that is
# the transition that was already measured on the 4.8 mm row -- this ladder asks
# whether THAT number reproduces, it does not re-ask where the guard should be.
#
# WHY THESE ny AND --strip NUMBERS (this is the part that is easy to get wrong).
#   With --pec-walls boxstudy builds NO PML in y: the y domain is the strip plus
#   the clean cells only, so (boxstudy.py's build, n_clean_y = n_clean - n_pml,
#   j0 = n_pml + n_clean_y)
#       ny   = n_strip + 2*n_clean = 12 + 2*NC        (nc18 -> 48, NOT 60)
#       j0   = n_clean                                (the strip's first y node)
#       j1   = j0 + n_strip = NC + 12                 (INCLUSIVE last strip node)
#   and cells = nx * ny * nz = 440 * ny * 33.  For nc18 that is ny 48 and
#   696960 cells, which is exactly the geometry of the recorded anchor and of
#   tem_project.py's own usage example (--ny 48 --strip 18 30).  settle_reduce.py
#   takes the strip as an INCLUSIVE NODE range ("j0 <= i <= j1",
#   tem_project.laplace_tem), so passing cells instead of nodes would shrink the
#   conductor by two nodes and move the ppm -- hence --strip <NC> $((NC + 12)).
#   The PML-box formulas of the sweeps (ny = 24 + 2*n_clean) DO NOT APPLY here.
#
# COST (nominal, from the G1350 anchor's own step rate; NOT re-measured here).
#   Every row is warm 2400 + guard <G> + acc 1350 = 5100 steps.  At the anchor's
#   3.4167e-07 s per CELL-step:
#       nc24  ny 60   871200 cells -> 1518 s ~  25 min
#       nc30  ny 72  1045440 cells -> 1822 s ~  30 min
#       nc36  ny 84  1219680 cells -> 2125 s ~  35 min
#       SERIAL TOTAL                 ~ 5465 s ~  91 min, plus seconds of reduction
#   Projections run ~+-20 %; the table prints each row's MEASURED wall time and
#   the rate it implies, so the projection is never what gets quoted.  Serial on
#   purpose: the per-run resident set has never been measured on this box and an
#   OOM at minute 40 wastes the row.
#
# PHASE 0 PRELUDE (the control pair) -- read this before quoting any ladder row.
#   Before the ladder, this script runs ONE pair of PRODUCTION-box solves at the
#   anchor's own clearance (n_clean 18), guard OFF and guard ON:
#
#   python3 tools/host/box/boxstudy.py --variant base --strip-cells 12 \
#       --n-pml 6 --n-clean 18 --n-guard <0|GUARD> \
#       --npz-out temp/box_width/clearance/dump_box_prod_g<G>.npz
#
#   (no --pec-walls).  Drop --pec-walls and boxstudy builds a PML in y instead of
#   a PEC wall, so (its build, n_clean_y = n_clean, j0 = n_pml + n_clean_y)
#       ny   = 2*n_pml + n_strip + 2*n_clean = 60          (nc18 -> 60, NOT 48)
#       j0   = n_pml + n_clean = 24     j1 = j0 + 12 = 36  (INCLUSIVE)
#   and the reduce MUST be --ny 60 --strip 24 36.  Handing it the PEC range
#   (--ny 48 --strip 18 30) on a ny-60 dump reads nodes shifted by n_pml = 6 and
#   returns a meaningless ppm.  The two ranges are NOT interchangeable, and the
#   PEC formulas above describe phase 1 only.
#
#   WHY.  The six numbers the ladder is read against (-347.810 -> +28.672 ppm,
#   alpha_lin 0.802272 -> 0.001430 Np/m, amp_taper 7.876277 -> 0.090045 %) were
#   all measured on the PEC box.  Phase 0 asks the prior question: does the guard
#   transition still appear when the lateral boundary is a PML (the production
#   cross-section) rather than a PEC wall?  Same nx 440, same nz 33, same
#   material, same reducer, same warm/acc -- only the lateral BC and ny differ.
#   If it does, the guard effect is not an artefact of the PEC wall.
#
#   COST: nx is NOT a knob (boxstudy's NX = 440 is a module constant; its 119-cell
#   "production mesh" is a print-only reference), so these are 440 x 60 x 33 =
#   871200-cell solves -- the size of the nc24 rung, not of the 119-cell mesh:
#       prod_g0     guard 0      3750 steps -> ~1116 s ~ 18 min 36 s
#       prod_g1350  guard GUARD  5100 steps -> ~1518 s ~ 25 min 18 s
#       PRELUDE SUBTOTAL                     ~2634 s ~ 43 min 54 s
#   so the whole script is ~8099 s ~ 135 min, not ~91 min.  That is the price of
#   the control; PRELUDE=0 skips phase 0 and restores the ladder-only cost.
#
#   THE FOUR PRE-DECLARED READINGS (fixed here, before the runs):
#     T1  the guard transition TRANSFERS to the PML cross-section if BOTH the
#         phase-0 alpha factor and taper factor are >= 10x (the PEC pair's own
#         factors are alpha x561.0 and taper x87.5).
#     T2  it DOES NOT TRANSFER if EITHER factor is < 2x: the PEC-wall transition
#         would then not be the production one and no ladder row could be read as
#         a production statement.
#     T3  anything in between is IN BETWEEN: both factors printed, neither claimed.
#     T4  the phase-0 UNGUARDED TEM ppm should reproduce a recorded production-box
#         unguarded TEM ppm to within $TARGET.  No such record is on disk, so T4 is
#         UNARMED unless PRELUDE_BASE_PPM is supplied -- it then says so instead
#         of substituting another estimator's number (rule 3).
#   Phase 0 GATES NOTHING mechanically: its rows never set the exit status.  A
#   failed phase-0 gate (unsettled, budget, missing dump, reducer error) is named
#   in the table's phase-0 block and in the STATUS line, and phase 1 runs anyway.
#   Phase 0 runs FIRST because its answer decides how the ladder is read, and
#   because it is the cheaper half of the run.
#
# RESTARTABLE: a row whose dump is already on disk (and non-empty) is not re-run,
#   it is only re-reduced -- an interrupted ladder resumes where it stopped.
#   --force re-runs everything from scratch over the existing dumps.
#
# Progress: each solve's stdout goes to
# temp/box_width/clearance/settle_clearance_nc<NC>.log and this script renders
# the solver's OWN line
#       step 1275/5100  25.00%  elapsed 640.1 s  eta 1922 s
# as a bar -- rewritten in place on a terminal, printed once a minute under nohup.
# Before that line exists the bar is driven by wall time against the projection
# and labelled ESTIMATE; a stalled log gets a [heartbeat] line.  Watch the raw
# log in a second shell with
#       tail -f temp/box_width/clearance/settle_clearance_nc24.log
#
# Usage:  bash tools/host/box/settle_clearance.sh [--plan | --dry-run] [--force]
#   --plan      print the ladder (geometry, cells, projections, the pre-declared
#               verdict rule); run nothing, write nothing
#   --dry-run   --plan PLUS the exact command line of every row (and whether the
#               row would be skipped); run nothing, write nothing
#   --force     re-run even if a dump is already on disk (overwrites it)
# Env:    CLEARANCE_OUT         output dir, default temp/box_width/clearance
#         CLEARANCE_NC          clearance list in cells, default "24 30 36"
#         CLEARANCE_GUARD       guard band in steps, default 1350
#         CLEARANCE_TARGET_PPM  |ppm| target for the verdict, default 100
#         PRELUDE=0             skip phase 0 (the production-box control pair)
#         PRELUDE_BASE_PPM=n    optional recorded PRODUCTION-box unguarded TEM ppm,
#                               arms reading T4; unset -> T4 says it cannot fire
#
# Files (under $CLEARANCE_OUT):
#   settle_clearance.log            this script's narrative
#   settle_clearance_reduce.txt     SETTLE/MODEL/TEM blocks per dump + one CLEAR line
#   settle_clearance_nc<NC>.log     full child stdout/stderr of that row
#   dump_box_clear_nc<NC>_g<G>.npz  the dumps
#   dump_box_prod_g<G>.npz          phase 0 dumps (PML y, ny 60)
#   settle_clearance_prod_g<G>.log  phase 0 child stdout/stderr
#
# A row that exits non-zero ABORTS the ladder: a bad flag, a missing kernel and an
# OOM are systematic, not row-specific.  Fix the cause and re-run the same
# command -- finished rows are skipped, the failed one is retried.

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"       # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                       # repository root
OUT="${CLEARANCE_OUT:-temp/box_width/clearance}"
LOG="$ROOT/$OUT/settle_clearance.log"
RED="$ROOT/$OUT/settle_clearance_reduce.txt"
NCS="${CLEARANCE_NC:-24 30 36}"
GUARD="${CLEARANCE_GUARD:-1350}"
TARGET="${CLEARANCE_TARGET_PPM:-100}"

usage() {
    printf '%s\n' \
        "usage: bash tools/host/box/settle_clearance.sh [--plan | --dry-run] [--force]" \
        "  --plan      print the ladder, projections and the verdict rule; run nothing" \
        "  --dry-run   --plan plus the exact command of every row; run nothing" \
        "  --force     re-run even if a dump is already on disk (overwrites it)" \
        "  CLEARANCE_OUT         output dir, default temp/box_width/clearance" \
        "  CLEARANCE_NC          clearance list in cells, default \"24 30 36\"" \
        "  CLEARANCE_GUARD       guard band in steps, default 1350" \
        "  CLEARANCE_TARGET_PPM  |ppm| target for the verdict, default 100" \
        "  PRELUDE=0             skip phase 0 (the production-box control pair)" \
        "  PRELUDE_BASE_PPM=n    recorded production-box unguarded TEM ppm (arms T4)"
}

PLAN=0
DRY=0
FORCE=0
for arg in "$@"; do
    case "$arg" in
        --plan)    PLAN=1 ;;
        --dry-run) PLAN=1; DRY=1 ;;
        --force)   FORCE=1 ;;
        -h|--help) usage; exit 0 ;;
        *)
            printf '[usage] FATAL: unknown argument: %s\n' "$arg" >&2
            usage >&2
            exit 2
            ;;
    esac
done

# --- the held part, and the one moving part ----------------------------------
WARM=2400                   # held: the ramp length (studies.py's n_warm)
ACC=1350                    # held: 4.000000 RF periods, on the DFT bin
STRIP=12                    # strip cells in y, held
PML=6                       # n_pml, held (x faces; --pec-walls keeps y free of it)
NX=440                      # x cells, held
NZ=33                       # z cells, held
PEC="--pec-walls"           # lateral BC, held (this is the box under test)
K_STRIP=6                   # strip's z node, held (settle_reduce.py's default)
RATE=3.4167e-07             # s per CELL-step, from the G1350 anchor (nominal)
MM_PER_CELL=0.2666666667    # one clearance cell = 1/3.75 mm of clearance per side
SETTLE_TOL=0.01             # emfit.studies.MS_SETTLE_TOL, quoted for the verdict
POLL=2                      # seconds between log polls
PROGRESS_EVERY=60           # seconds between progress prints when not a terminal

# The already-measured rung of this ladder, and the UNGUARDED series it is
# compared against.  Both are recorded numbers, quoted -- never recomputed here.
ANCHOR_NC=18
ANCHOR_DUMP="temp/box_width/dump_box_base_pec_g1350.npz"
ANCHOR_LOG="temp/box_width/settle_guard_g1350.log"
ANCHOR_RED="temp/box_width/settle_guard_reduce.txt"   # the reduce file the anchor pair is read FROM
ANCHOR_U_TAG="g0r"          # settle_reduce --tag of the UNGUARDED half of the anchor pair
ANCHOR_G_TAG="g1350"        # ... and of the GUARDED half
REF_ANCHOR_PPM="+28.672"    # nc18 (4.8 mm), guarded, --ny 48 --strip 18 30 (quoted fallback)
REF_ANCHOR_ALPHA="0.001430"
REF_ANCHOR_TAPER="0.090045"
# nc ppm -- flux_est.py CE2 (flux-weighted RX, two-wave, x >= 20 mm, PML box).
# PROVENANCE ONLY: a different estimator from every number this script computes.
REF_FLUX_CE2="18 6256.4 24 2032.5 30 780.0 36 435.4"

# --- PHASE 0 (prelude): the production-box control pair -----------------------
# The anchor clearance (nc18), but the lateral boundary is boxstudy's PML in y
# (no --pec-walls) instead of the PEC wall: the production cross-section on this
# line.  With a PML, n_clean_y = n_clean (NOT n_clean - n_pml), so
#   ny = 2*n_pml + n_strip + 2*n_clean = 12 + 12 + 36 = 60   (NOT 48)
#   j0 = n_pml + n_clean = 24      j1 = j0 + n_strip = 36    (INCLUSIVE)
# and the reduce gets --ny 60 --strip 24 36.  The PEC range (18 30) on a ny-60
# dump reads nodes shifted by n_pml = 6 and produces a meaningless ppm.
REF_ANCHOR_U_PPM="-347.810"     # nc18 PEC, guard 0,  TEM tag=g0r (quoted fallback)
REF_ANCHOR_U_ALPHA="0.802272"   # nc18 PEC, guard 0,  SETTLE alpha_lin
REF_ANCHOR_U_TAPER="7.876277"   # nc18 PEC, guard 0,  SETTLE amp_taper_pct
PRELUDE_ON="${PRELUDE:-0}"      # DEFAULT 0 -> ladder only; PRELUDE=1 opts in
                                # to phase 0 (boxstudy's base box, NOT the production box)
PRELUDE_BASE_PPM="${PRELUDE_BASE_PPM:-}"   # recorded prod-box unguarded TEM ppm (T4)
P_NCLEAN=18                     # the anchor's clearance, held
P_GUARDS="0 $GUARD"             # guard OFF, guard ON
P_NY=$(( 2 * PML + STRIP + 2 * P_NCLEAN ))   # 60
P_J0=$(( PML + P_NCLEAN ))                   # 24
P_J1=$(( P_J0 + STRIP ))                     # 36
P_CELLS="$(awk -v nx="$NX" -v ny="$P_NY" -v nz="$NZ" 'BEGIN { printf "%d", nx * ny * nz }')"
PRELUDE_TAGS=""
P_NR=0
if [ "$PRELUDE_ON" != "0" ]; then
    for _g in $P_GUARDS; do
        PRELUDE_TAGS="${PRELUDE_TAGS:+$PRELUDE_TAGS }prod_g${_g}"
        P_NR=$(( P_NR + 1 ))
    done
fi

if [ "$PLAN" -eq 1 ]; then
    LOG=/dev/null           # plan/dry mode writes NOTHING
    RED=/dev/null
fi

# boxstudy's imports live in the project venv; the earlier sweeps assumed the
# operator had exported it.  Set it here if it is not already on PYTHONPATH.  The
# compiled kernel (emfit_core) is installed INTO the venv's site-packages by
# `pip install -e .`, but README's explicit-compiler recipe writes it to
# build/cpp instead, so either directory is enough to make the import work.
PP_ADDED=""
for _PP in "$ROOT/.venv/lib/python3.12/site-packages" "$ROOT/build/cpp"; do
    [ -d "$_PP" ] || continue
    case ":${PYTHONPATH:-}:" in
        *":$_PP:"*) : ;;
        *) PYTHONPATH="$_PP${PYTHONPATH:+:$PYTHONPATH}"
           PP_ADDED="${PP_ADDED:+$PP_ADDED:}$_PP" ;;
    esac
done
[ -n "$PP_ADDED" ] && export PYTHONPATH

[ "$PLAN" -eq 0 ] && mkdir -p "$ROOT/$OUT"
cd "$ROOT" || exit 2            # every path below is relative to the root

say() { printf '%s\n' "$*" | tee -a "$LOG"; }
hms() { awk -v s="$1" 'BEGIN { printf "%d min %02d s", int(s / 60), s % 60 }'; }
mm_of() { awk -v n="$1" -v m="$MM_PER_CELL" 'BEGIN { printf "%.1f", n * m }'; }
cells_of() { awk -v n="$1" -v nx="$NX" -v nz="$NZ" 'BEGIN { printf "%d", nx * (12 + 2 * n) * nz }'; }
secs_of() { awk -v c="$1" -v s="$2" -v r="$RATE" 'BEGIN { printf "%d", c * s * r + 0.5 }'; }

# The anchor pair is READ out of settle_reduce.py's own output, never re-typed:
#   anchor_ppm <tag>  ->  the ppm= field of the TEM block carrying that tag=
# (nothing is printed when the file or the line is absent; the caller says so).
anchor_ppm() {
    [ -s "$ROOT/$ANCHOR_RED" ] || return 0
    awk -v want="$1" '
        $1 == "TEM" {
            t = ""; p = ""
            for (i = 2; i <= NF; i++) {
                if ($i ~ /^tag=/) t = substr($i, 5)
                if ($i ~ /^ppm=/) p = substr($i, 5)
            }
            if (t == want && p != "") { print p; exit }
        }' "$ROOT/$ANCHOR_RED" 2>/dev/null
}
ANCHOR_G_PPM="$(anchor_ppm "$ANCHOR_G_TAG")"
ANCHOR_U_PPM="$(anchor_ppm "$ANCHOR_U_TAG")"
[ -n "$ANCHOR_G_PPM" ] || ANCHOR_G_PPM="$REF_ANCHOR_PPM"    # recorded, same value
ANCHOR_DELTA_PPM="-"
if [ -n "$ANCHOR_G_PPM" ] && [ -n "$ANCHOR_U_PPM" ]; then
    ANCHOR_DELTA_PPM="$(awk -v g="$ANCHOR_G_PPM" -v u="$ANCHOR_U_PPM" \
        'BEGIN { printf "%+.1f", g - u }')"
fi
# the CE2 number at the anchor's n_clean, and how far off the old cross-estimator
# "delta" was there; both are used only by the printed rule 3.
ANCHOR_FLUX_PPM="$(awk -v nc="$ANCHOR_NC" -v s="$REF_FLUX_CE2" 'BEGIN {
    n = split(s, a, " ")
    for (i = 1; i < n; i += 2) if (a[i] == nc) { printf "%s", a[i + 1]; exit }
    printf "?" }')"
OVERSHOOT="$(awk -v f="$ANCHOR_FLUX_PPM" -v d="$ANCHOR_DELTA_PPM" 'BEGIN {
    f += 0; d += 0
    if (f > 0 && d > 0) printf "%.1f", f / d; else printf "?" }')"

# --- argument sanity for the list before anything is announced ----------------
for _nc in $NCS; do
    case "$_nc" in
        ''|*[!0-9]*)
            printf '[usage] FATAL: CLEARANCE_NC must be whole clearance cells, got "%s"\n' "$_nc" >&2
            exit 2
            ;;
    esac
    if [ "$_nc" -le "$PML" ]; then
        printf '[usage] FATAL: n_clean %s must exceed n_pml %s (boxstudy derives\n' "$_nc" "$PML" >&2
        printf '        n_clean_y = n_clean - n_pml; at or below it the y box has no\n' >&2
        printf '        clean cells left.\n' >&2
        exit 2
    fi
done

NSTEP=$(( WARM + GUARD + ACC ))
NRUN=0
for _nc in $NCS; do NRUN=$((NRUN + 1)); done

say "================================================================"
say " CLEARANCE ladder under the settling guard: does the floor move?  $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " mode    $([ "$PLAN" -eq 1 ] && { [ "$DRY" -eq 1 ] && echo 'DRY RUN -- nothing is executed' || echo 'PLAN ONLY -- nothing is executed'; } || echo 'RUN')"
say " root    $ROOT"
say " pythonpath  ${PP_ADDED:-not touched (already on PYTHONPATH, or no .venv/build/cpp to add)}"
say " out     $OUT"
say " log     $LOG"
say " reduce  $RED"
say " rows    CLEARANCE = $NCS clearance cells   (strip $STRIP, n_pml $PML, warm $WARM, acc $ACC held)"
say " guard   $GUARD steps in every row  ->  nsteps = $WARM + $GUARD + $ACC = $NSTEP"
say "         the guard is the ONLY thing this ladder turns on.  The like-for-like"
say "         baseline is the SAME box at n_guard 0, read by the SAME reducer"
say "         ($ANCHOR_RED TEM tag=$ANCHOR_U_TAG), never another estimator"
say " box     $PEC -> ny = 12 + 2*n_clean, j0 = n_clean, j1 = n_clean + $STRIP (inclusive)"
say " cells   nx $NX * ny * nz $NZ"
say " target  |ppm| <= $TARGET is a gate on 0 (k0) on this same estimator, and is"
say "         also the tolerance for agreement with the guarded anchor's TEM ppm"
say "         ($TARGET ppm).  It is never applied to a CE2 number.  (Env: CLEARANCE_TARGET_PPM)"

# --- the held reference numbers, and where they come from --------------------
say ""
say " RECORDED REFERENCE (quoted, not re-run here)"
say "   guarded anchor   n_clean $ANCHOR_NC = $(mm_of $ANCHOR_NC) mm, guard $GUARD, on THIS ladder's box"
say "                    (PEC, ny 48 = 12 + 2*$ANCHOR_NC, --strip $ANCHOR_NC $((ANCHOR_NC + STRIP))):"
say "                    ppm $ANCHOR_G_PPM   alpha_lin $REF_ANCHOR_ALPHA Np/m   amp_taper $REF_ANCHOR_TAPER %"
say "                    from $ANCHOR_DUMP"
if [ -s "$ROOT/$ANCHOR_DUMP" ]; then
    say "                    on disk: $(wc -c <"$ROOT/$ANCHOR_DUMP") bytes$( [ -f "$ROOT/$ANCHOR_LOG" ] && echo ", log $ANCHOR_LOG" || echo ', log absent')"
else
    say "                    NOT on disk -- the anchor above is a quoted number only"
    say "                    and this script cannot re-check it.  That does not stop"
    say "                    the ladder: the rungs are still comparable to each other."
fi
say "   like-for-like   the SAME box, SAME reducer, unguarded vs guarded -- this is the"
say "   baseline         baseline a rung is measured against (rule 2):"
if [ -n "$ANCHOR_U_PPM" ] && [ -n "$ANCHOR_G_PPM" ]; then
    say "                    unguarded  TEM tag=$ANCHOR_U_TAG       ppm $ANCHOR_U_PPM"
    say "                    guarded    TEM tag=$ANCHOR_G_TAG     ppm $ANCHOR_G_PPM"
    say "                    delta                            $ANCHOR_DELTA_PPM ppm"
    say "                    read from $ANCHOR_RED (the anchor row in the table)"
else
    say "                    MISSING: no 'TEM ... tag=$ANCHOR_U_TAG' / 'tag=$ANCHOR_G_TAG' ppm pair"
    say "                    in $ANCHOR_RED.  The delta row prints '-' and no number"
    say "                    is invented."
fi
say "   flux-weighted CE2 series -- PROVENANCE ONLY, NOT a baseline here:"
printf '                    '; for _nc in $NCS; do
    _u=$(awk -v nc="$_nc" -v s="$REF_FLUX_CE2" 'BEGIN{n=split(s,a," ");for(i=1;i<n;i+=2)if(a[i]==nc){printf "%s",a[i+1];exit}printf "?"}')
    printf 'nc%s (%s mm) %s ppm   ' "$_nc" "$(mm_of "$_nc")" "$_u"
done; printf '\n'
say "                    flux_est.py's two-wave fit of the flux-weighted RX amplitude,"
say "                    x >= 20 mm (349 stations), PML box ny = 24 + 2*n_clean.  Different"
say "                    amplitude, window, fit AND box from every number this ladder"
say "                    computes, so it is quoted accurately and never subtracted from a"
say "                    guarded ppm (rule 3)."

# --- phase 0 banner: fixed HERE, like the verdict rule, before the first run --
say ""
say " PHASE 0 PRELUDE (the control pair) -- fixed before the runs; it gates NOTHING"
if [ "$PRELUDE_ON" = "0" ]; then
    say "   default (PRELUDE unset or 0) -> phase 0 skipped; PRELUDE=1 opts in."
    say "   Phase 1 below runs alone."
else
    _p0s=$(( WARM + ACC ))
    _p1s=$(( WARM + GUARD + ACC ))
    _p0n=$(secs_of "$P_CELLS" "$_p0s")
    _p1n=$(secs_of "$P_CELLS" "$_p1s")
    P_TOTP=$(( _p0n + _p1n ))
    say "   asks    does the guard transition survive the lateral boundary becoming a PML?"
    say "           Every number phase 1 is read against (ppm, alpha_lin, amp_taper) was"
    say "           measured on a PEC box.  Phase 0 rebuilds the SAME clearance with NO"
    say "           $PEC, so boxstudy puts a PML in y there.  Same nx $NX, same nz $NZ,"
    say "           same material, same reducer, same warm $WARM and acc $ACC -- only the"
    say "           lateral BC and ny differ."
    say "   NOT the production box.  This is boxstudy's own base box.  nx $NX is its"
    say "           module constant NX (boxstudy.py:119), NOT a flag, so the production"
    say "           nx 119 / 235620 cells cannot be expressed here at all.  ny $P_NY and"
    say "           nz $NZ match production; the x length does not: $NX cells = 117.3 mm"
    say "           at 1/3.75 mm per cell.  No number here is a production-box number."
    say "   scope   phase 0 therefore asks a NARROWER question: does the guard care about"
    say "           the LATERAL WALL TYPE?  Whether that answer transfers to the production"
    say "           box is the open, unmeasured question -- this pair does not settle it."
    say "   box     ny $P_NY = 2*$PML + $STRIP + 2*$P_NCLEAN   (n_clean_y = n_clean, NOT n_clean - n_pml)"
    say "           strip $P_J0..$P_J1 (INCLUSIVE nodes: j0 = n_pml + n_clean_y)   n_clean $P_NCLEAN = $(mm_of $P_NCLEAN) mm"
    say "           cells $P_CELLS = $NX x $P_NY x $NZ  -- nx is boxstudy's module constant"
    say "           (boxstudy.py:119), so this is the nc24 rung's size in x."
    say "           the reduce MUST get --ny $P_NY --strip $P_J0 $P_J1.  The PEC range"
    say "           (--ny 48 --strip 18 30) on a ny-$P_NY dump reads nodes shifted by"
    say "           n_pml = $PML and returns a meaningless ppm."
    say "   steps   prod_g0 $WARM + 0 + $ACC = $_p0s    prod_g$GUARD $WARM + $GUARD + $ACC = $_p1s"
    say "   cost    ~$_p0n s + ~$_p1n s = ~$P_TOTP s (~$(hms "$P_TOTP")) at ${RATE} s per cell-step"
    say "   order   first, before the ladder: its answer decides how the ladder is read,"
    say "           and it is the cheaper half.  PRELUDE=0 skips it."
    say ""
    say "   PRE-DECLARED READINGS (T1-T4), fixed now and not re-worded later"
    say "   T1  TRANSFERS    if the phase-0 alpha factor AND taper factor are both >= 10x"
    say "                    (the PEC pair's own factors are alpha x561.0, taper x87.5)"
    say "   T2  NO TRANSFER  if EITHER factor is < 2x: the PEC-wall transition is then not"
    say "                    the production one, and no ladder row may be read as a"
    say "                    production statement"
    say "   T3  IN BETWEEN   anything else: both factors printed, neither claimed"
    say "   T4  CONTROL      the phase-0 UNGUARDED TEM ppm should reproduce a recorded"
    say "                    production-box unguarded TEM ppm to within $TARGET ppm.  No such"
    say "                    record is on disk, so T4 is UNARMED unless"
    say "                    PRELUDE_BASE_PPM=<ppm> is supplied -- it then says so, and"
    say "                    substitutes no other estimator's number (rule 3)"
    say "   the six reference numbers phase 0 is read against (PEC box, quoted):"
    say "     guard 0       ppm $REF_ANCHOR_U_PPM   alpha_lin $REF_ANCHOR_U_ALPHA Np/m   amp_taper $REF_ANCHOR_U_TAPER %"
    say "     guard $GUARD     ppm $REF_ANCHOR_PPM   alpha_lin $REF_ANCHOR_ALPHA Np/m   amp_taper $REF_ANCHOR_TAPER %"
fi

# --- the verdict rule, fixed HERE and printed BEFORE the first run -----------
say ""
say " VERDICT RULE (fixed before the runs; nothing below may be re-worded later)"
say "   0. VALIDITY.  A rung counts only if its dump exists and non-empty, its log"
say "      carries one 'SETTLE verdict:' line, and settle_reduce.py printed a 'TEM'"
say "      line with a ppm.  A rung missing any of these is not read at all."
say "   1. SETTLEDNESS.  A rung whose SETTLE beta half-split drift |b1-b2|/|b|"
say "      EXCEEDS MS_SETTLE_TOL = $SETTLE_TOL is an unsettled record: its ppm may be"
say "      printed but not quoted, and the answer is then 'grow the guard', not"
say "      anything about clearance."
say "   2. SAME-ESTIMATOR INPUTS ONLY.  A rung is compared to exactly two numbers,"
say "      both settle_reduce.py TEM ppm on THIS box (PEC, ny = 12 + 2*n_clean):"
say "        (a) k0: |ppm_rung| <= $TARGET counts as no measurable excess over k0;"
say "        (b) the guarded anchor $ANCHOR_G_PPM ppm at nc$ANCHOR_NC ($(mm_of $ANCHOR_NC) mm) -- the rung whose"
say "            guard transition is already recorded, on the same box and reducer:"
say "            |ppm_rung - anchor| <= $TARGET counts as the same reading at a wider"
say "            clearance."
say "      The size of the effect this ladder is testing for is the anchor's own"
say "      same-reducer unguarded -> guarded delta, $ANCHOR_U_PPM -> $ANCHOR_G_PPM ="
say "      $ANCHOR_DELTA_PPM ppm (TEM tag=$ANCHOR_U_TAG vs tag=$ANCHOR_G_TAG in $ANCHOR_RED)."
say "   3. NO CROSS-ESTIMATOR ARITHMETIC.  The flux-weighted CE2 series"
say "      (+6256.4/+2032.5/+780.0/+435.4 at nc18/24/30/36) is NOT an input to any"
say "      rule.  It is a different amplitude, window, fit and box (see the header),"
say "      so the difference between a guarded TEM ppm and one of those magnitudes is"
say "      not a guard effect.  The old 'delta' column took exactly that difference and"
say "      is gone; at nc$ANCHOR_NC it overstated the guard's effect by x$OVERSHOOT"
say "      (CE2 $ANCHOR_FLUX_PPM ppm vs a like-for-like $ANCHOR_DELTA_PPM ppm)."
say "   4. NO AUTOMATIC FLOOR LABEL.  The script prints, per rung, the same-estimator"
say "      ppm, its distance from the guarded anchor and its settledness.  It does NOT"
say "      stamp a floor verdict ('floor removed' / 'floor moved' / 'no floor'): a"
say "      floor claim spans a"
say "      ladder wider than these rungs and boxes this script does not build, and the"
say "      printed numbers are that claim's INPUT, not a substitute for making it."
say "   5. INTERPRETATION LIMIT.  This ladder moves n_clean and nothing else, so it"
say "      can say 'no measurable excess at or above X mm on this box'.  It cannot say"
say "      what happens below the narrowest rung: that needs an nc12 row."

# --- preflight: fail fast, BEFORE the first 25-minute run --------------------
FPY=""
if ! command -v python3 >/dev/null 2>&1; then
    if [ "$PLAN" -eq 1 ]; then
        say ""
        say "  preflight   WARNING: python3 not on PATH (plan/dry run: reported, not fatal)"
    else
        say ""
        say "  preflight   FATAL: python3 not on PATH -- python3 runs every row.  Nothing was run."
        say " STATUS  FAILED (rc 2)"
        say "================================================================"
        exit 2
    fi
else
    FPY="$(python3 -V 2>&1)"
fi

_missing=""
for f in tools/host/box/boxstudy.py tools/host/box/settle_reduce.py; do
    [ -f "$ROOT/$f" ] || _missing="$_missing $f"
done
if [ -n "$_missing" ]; then
    say ""
    say "  preflight   FATAL: missing under $ROOT:$_missing"
    say "              Nothing was run."
    say " STATUS  FAILED (rc 2)"
    say "================================================================"
    exit 2
fi

# The two things that actually break a boxstudy run here: the package must
# import (emfit.evolve is what studies' step loop pulls in) and the compiled
# kernel must resolve to a real file, not a stale/absent build.
IMPORT_STATUS="$(python3 - <<'PY' 2>&1
import importlib, os
try:
    import emfit.evolve                       # noqa: F401  (studies' step loop)
except Exception as exc:                      # noqa: BLE001
    print("FATAL emfit.evolve: %s: %s" % (type(exc).__name__, exc)); raise SystemExit(0)
try:
    ec = importlib.import_module("emfit_core")
except Exception as exc:                      # noqa: BLE001
    print("FATAL emfit_core: %s: %s" % (type(exc).__name__, exc)); raise SystemExit(0)
f = getattr(ec, "__file__", None) or "?"
print("ok emfit.evolve + emfit_core at %s%s" % (f, "" if os.path.exists(f) else " (MISSING ON DISK)"))
PY
)"
MEM="$(awk '/^MemAvailable:/ {printf "%.1f GiB free mem", $2/1048576}' /proc/meminfo 2>/dev/null)"
DISK="$(df -Pk "$ROOT/$OUT" 2>/dev/null | awk 'NR==2 {printf "%.1f GiB free disk", $4/1048576}')"
say ""
say "  preflight   python3 ${FPY:-?}"
say "  imports     $IMPORT_STATUS"
say "  machine     nproc $(nproc 2>/dev/null || echo '?')${MEM:+   $MEM}${DISK:+   $DISK}"
case "$IMPORT_STATUS" in
    ok*) : ;;
    *)
        if [ "$PLAN" -eq 1 ]; then
            say "              (plan/dry run: reported, not fatal)"
        else
            say "              FATAL: boxstudy cannot import its own dependencies above."
            say "              Nothing was run.  Fix the import path (PYTHONPATH / the venv)"
            say "              and re-run."
            say " STATUS  FAILED (rc 2)"
            say "================================================================"
            exit 2
        fi
        ;;
esac
if [ "$GUARD" != "1350" ]; then
    say "  WARNING     CLEARANCE_GUARD=$GUARD, not 1350.  The guarded anchor"
    say "              ($ANCHOR_G_PPM ppm at $(mm_of $ANCHOR_NC) mm) and the like-for-like baselines"
    say "              (TEM tag=$ANCHOR_U_TAG / tag=$ANCHOR_G_TAG in $ANCHOR_RED) were measured"
    say "              at guard 1350.  This ladder is then NOT comparable to them --"
    say "              read the rungs against each other only."
fi
say "================================================================"

# --- plan / dry-run: derive every row, run nothing, write nothing ------------
if [ "$PLAN" -eq 1 ]; then
    TOT=0
    TOTP=0
    say ""
    if [ "$PRELUDE_ON" != "0" ]; then
        for _g in $P_GUARDS; do
            _ps=$(( WARM + _g + ACC ))
            _pnom=$(secs_of "$P_CELLS" "$_ps")
            TOTP=$(( TOTP + _pnom ))
            _pdump="$OUT/dump_box_prod_g${_g}.npz"
            say "  --- PHASE 0  prod_g$_g  ny $P_NY = 2*$PML + $STRIP + 2*$P_NCLEAN   strip $P_J0..$P_J1 (inclusive nodes)  $(mm_of $P_NCLEAN) mm  ---"
            say "      boundary $PEC OMITTED -> PML y walls, n_clean_y = n_clean = $P_NCLEAN  (boxstudy"
            say "               base box, nx $NX NOT producible at 119: not a production-box number)"
            say "      cells   $P_CELLS = $NX x $P_NY x $NZ   steps $_ps   nominal ${_pnom} s ($(hms "$_pnom"))"
            if [ -s "$ROOT/$_pdump" ]; then
                say "      dump on disk ($(wc -c <"$ROOT/$_pdump") bytes): the solve WOULD be skipped, reduced only"
            fi
            if [ "$DRY" -eq 1 ]; then
                printf '      python3 %q --variant base --strip-cells %s --n-pml %s --n-clean %s --n-guard %s --npz-out %q >>%q 2>&1\n' \
                    "$ROOT/tools/host/box/boxstudy.py" "$STRIP" "$PML" "$P_NCLEAN" "$_g" \
                    "$ROOT/$_pdump" "$ROOT/$OUT/settle_clearance_prod_g${_g}.log"
            fi
            printf '      python3 %q --warm %s --acc %s --tag prod_g%s --ny %s --nz %s --k-strip %s --strip %s %s %q\n' \
                "$ROOT/tools/host/box/settle_reduce.py" "$WARM" "$ACC" "$_g" "$P_NY" \
                "$NZ" "$K_STRIP" "$P_J0" "$P_J1" "$ROOT/$_pdump"
        done
        say ""
    else
        say "  --- PHASE 0  SKIPPED (default: PRELUDE unset/0; set PRELUDE=1 to run it)  ---"
        say ""
    fi
    for _nc in $NCS; do
        _ny=$(( 12 + 2 * _nc ))
        _j0=$_nc
        _j1=$(( _nc + STRIP ))
        _cells=$(cells_of "$_nc")
        _nom=$(secs_of "$_cells" "$NSTEP")
        TOT=$(( TOT + _nom ))
        _dump="$OUT/dump_box_clear_nc${_nc}_g${GUARD}.npz"
        say "  --- nc$_nc  ny $_ny = 12 + 2*$_nc  strip $_j0..$_j1 (inclusive nodes)  $(mm_of "$_nc") mm  ---"
        say "      cells   $_cells = $NX x $_ny x $NZ   steps $NSTEP   nominal ${_nom} s ($(hms "$_nom"))"
        if [ -s "$ROOT/$_dump" ]; then
            say "      dump on disk ($(wc -c <"$ROOT/$_dump") bytes): the solve WOULD be skipped, reduced only"
        fi
        if [ "$DRY" -eq 1 ]; then
            printf '      python3 %q --variant base --strip-cells %s --n-pml %s --n-clean %s %s --n-guard %s --npz-out %q >>%q 2>&1\n' \
                "$ROOT/tools/host/box/boxstudy.py" "$STRIP" "$PML" "$_nc" "$PEC" "$GUARD" \
                "$ROOT/$_dump" "$ROOT/$OUT/settle_clearance_nc${_nc}.log"
        fi
        printf '      python3 %q --warm %s --acc %s --tag nc%s --ny %s --nz %s --k-strip %s --strip %s %s %q\n' \
            "$ROOT/tools/host/box/settle_reduce.py" "$WARM" "$ACC" "$_nc" "$_ny" \
            "$NZ" "$K_STRIP" "$_j0" "$_j1" "$ROOT/$_dump"
    done
    say ""
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] all $NRUN rows are the same box: strip $STRIP, n_pml $PML,"
    say "          $PEC, warm $WARM, acc $ACC, guard $GUARD.  Only --n-clean moves, and with"
    say "          it only ny (12 + 2*n_clean) and the strip's node range."
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] serial total ~ $TOT s ~ $(hms "$TOT") at ${RATE} s per cell-step"
    if [ "$PRELUDE_ON" = "0" ]; then
        say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] phase totals: phase 0 skipped (default; PRELUDE=1 to run it); phase 1 ~ $TOT s ~ $(hms "$TOT"); grand ~ $TOT s ~ $(hms "$TOT")"
        say "          run count: $NRUN ladder solves (the like-for-like anchor row is READ"
        say "          from $ANCHOR_RED, not re-run and not re-reduced)"
    else
        _gtot=$(( TOT + TOTP ))
        say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] phase totals: phase 0 (prelude) ~ $TOTP s ~ $(hms "$TOTP"); phase 1 (ladder) ~ $TOT s ~ $(hms "$TOT"); grand ~ $_gtot s ~ $(hms "$_gtot")"
        say "          both phases at ${RATE} s per cell-step.  Run count: $P_NR prelude solve(s)"
        say "          + $NRUN ladder solves; the like-for-like anchor row is READ from"
        say "          $ANCHOR_RED, not re-run and not re-reduced."
    fi
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] NOTE: settle_reduce.py's SETTLE line reports nsteps = warm + acc"
    say "          = $(( WARM + ACC )), because the reducer does not know about the guard.  The RECORD"
    say "          is $NSTEP steps; the table's nsteps column is the record."
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] NOTE: settle_reduce.py's MODEL block models the UNGUARDED"
    say "          turn-on (it assumes the ramp ends where the window opens), so on a"
    say "          guarded row it is not a prediction of that row.  The table does not"
    say "          read it; it is kept in the reduce file because it is the dump's own"
    say "          output and deleting it would be editing a measurement."
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] NOTE: the like-for-like anchor row comes from $ANCHOR_RED"
    say "          (TEM tag=$ANCHOR_U_TAG vs tag=$ANCHOR_G_TAG), read at run time and never"
    say "          recomputed here: those two records are already on disk and this script"
    say "          does not re-reduce them.  If the file is absent the row prints '-' and"
    say "          says so -- no number is invented to fill it."
    say "================================================================"
    say " STATUS  ok ($([ "$DRY" -eq 1 ] && echo 'dry run' || echo 'plan') -- nothing run)"
    exit 0
fi

# --- live progress -----------------------------------------------------------
# The child's own line is the only trustworthy clock:
#   step 1275/5100  25.00%  elapsed 640.1 s  eta 1922 s
# boxstudy prints it every 25 steps (boxstudy.py's frame_callback wrapper).
progress_fields() {   # progress_fields <log> <nsteps>
    awk -v total="$2" '
        $1 == "step" && $2 ~ /^[0-9]+\/[0-9]+$/ { last = $0; have = 1 }
        END {
            if (!have) { printf "0\t?\t?\t?\t?\n"; exit }
            split(last, f, " ")
            pct = f[3]; gsub(/%/, "", pct)
            printf "1\t%s\t%s\t%s %s\t%s %s\n", pct, f[2], f[5], f[6], f[8], f[9]
        }' "$1" 2>/dev/null
}
bar() {          # bar <pct 0..100> <width>
    local p="$1" w="$2" f i s=""
    [ "$p" -lt 0 ] 2>/dev/null && p=0
    [ "$p" -gt 100 ] 2>/dev/null && p=100
    f=$(( p * w / 100 ))
    for (( i = 0; i < w; i++ )); do
        if [ "$i" -lt "$f" ]; then s="$s#"; else s="$s."; fi
    done
    printf '%s' "$s"
}

LASTSHOW=0
LASTN=""
render_progress() {   # render_progress <tag> <eta_nominal> <t0> <nsteps>
    local tag="$1" eta="$2" t0="$3" total="$4"
    local have pct n el et now wall left pctnum est line
    IFS=$'\t' read -r have pct n el et < <(progress_fields "$RUNLOG" "$total")
    now=$(date +%s)
    wall=$(( now - t0 ))
    est=""
    if [ "$have" = "1" ] && [ "$et" != "?" ] && [ "$el" != "?" ]; then
        pctnum="${pct%%.*}"; [ -z "$pctnum" ] && pctnum=0
        el="${el% s}"; et="${et% s}"
        line="step $n"
    else
        # No solver line yet (imports, geometry build, the first 25 steps):
        # drive the bar from wall time against the projection and LABEL it, so a
        # projected number is never mistaken for a measured one.
        est="ESTIMATE "
        pctnum=$(( eta > 0 ? wall * 100 / eta : 0 ))
        [ "$pctnum" -gt 99 ] && pctnum=99
        el="$wall"
        left=$(( eta - wall )); [ "$left" -lt 0 ] && left=0
        et="$left"
        line="?/$total"
    fi
    if [ -t 1 ]; then
        printf '\r  %-7s [%s] %3d%%  %-12s elapsed %6s s  eta %6s s %s   ' \
            "$tag" "$(bar "$pctnum" 20)" "$pctnum" "$line" "$el" "$et" "$est"
    else
        if [ $(( now - LASTSHOW )) -ge "$PROGRESS_EVERY" ] || [ "$LASTSHOW" -eq 0 ]; then
            printf '  %-7s [%s] %3d%%  %-12s elapsed %6s s  eta %6s s %s\n' \
                "$tag" "$(bar "$pctnum" 20)" "$pctnum" "$line" "$el" "$et" "$est"
            LASTSHOW=$now
        fi
        # heartbeat: the own line is what says the solve is alive, so say so when
        # it has stopped advancing instead of leaving a silent minute.
        if [ "$n" != "$LASTN" ]; then
            LASTN="$n"
        elif [ "$have" = "1" ] && [ $(( now - LASTSHOW )) -lt "$POLL" ]; then
            printf '  [heartbeat] %s log has not advanced past %s for a poll (elapsed %s s)\n' \
                "$tag" "$n" "$wall"
        fi
    fi
}

# free disk is the other way a multi-hour dump run dies: ~63 MB per dump.
_now_free_kb() { df -Pk "$ROOT/$OUT" 2>/dev/null | awk 'NR==2 {print $4}'; }
disk_gate() {    # disk_gate <needed_mb>
    local need="$1" free_kb
    free_kb="$(_now_free_kb)"
    [ -n "${free_kb:-}" ] || return 1
    [ "$free_kb" -ge "$(( need * 1024 ))" ]
}

# --- interruption -------------------------------------------------------------
CHILD=""
RUNLOG=""
on_signal() {
    trap '' INT TERM
    printf '\n'
    say "[interrupt] signal received -- stopping the solve"
    if [ -n "$CHILD" ] && kill -0 "$CHILD" 2>/dev/null; then
        kill -TERM "$CHILD" 2>/dev/null
        for _ in 1 2 3 4 5 6; do
            kill -0 "$CHILD" 2>/dev/null || break
            sleep 1
        done
        kill -0 "$CHILD" 2>/dev/null && kill -KILL "$CHILD" 2>/dev/null
    fi
    say "            nothing was recorded as done; the dump (if any) is incomplete"
    say "            interrupted, rerun the same command to resume"
    exit 130
}
trap on_signal INT TERM

: >"$RED"
fail=0
t_all0=$(date +%s)

# --- PHASE 0: the production-box control pair -------------------------------
# Additive and NON-GATING.  It runs first, it writes the same kind of CLEAR line
# (same key names, so ONE table can show both phases), and every gate failure it
# hits is recorded in p_gate and repeated in the STATUS line -- it never touches
# $fail, so it can neither abort the ladder nor change this script's exit status.
p_rows=0
p_gate=""
if [ "$PRELUDE_ON" != "0" ]; then
    pi=0
    for p_g in $P_GUARDS; do
        pi=$(( pi + 1 ))
        PTAG="prod_g${p_g}"
        P_STEPS=$(( WARM + p_g + ACC ))
        P_NOMINAL=$(secs_of "$P_CELLS" "$P_STEPS")
        P_BUDGET="$(awk -v n="$P_NOMINAL" 'BEGIN{printf "%d", 1.35*n}')"
        P_DUMP="$OUT/dump_box_prod_g${p_g}.npz"
        RUNLOG="$ROOT/$OUT/settle_clearance_prod_g${p_g}.log"
        P_ELAPSED=""

        say ""
        say "----------------------------------------------------------------"
        say "[prelude $pi/$P_NR] $PTAG  n_clean $P_NCLEAN  clearance $(mm_of "$P_NCLEAN") mm  ny $P_NY = 2*$PML + $STRIP + 2*$P_NCLEAN"
        say "             boundary $PEC OMITTED -> PML y walls (boxstudy base box, NOT production)"
        say "             strip    nodes $P_J0..$P_J1 (inclusive), k_strip $K_STRIP, nz $NZ, nx $NX"
        say "             cells    $P_CELLS   steps $WARM + $p_g + $ACC = $P_STEPS"
        say "             nominal  ${P_NOMINAL} s ($(hms "$P_NOMINAL"))   budget ${P_BUDGET} s"
        say "             dump     $P_DUMP"

        if [ -s "$ROOT/$P_DUMP" ] && [ "$FORCE" -eq 0 ]; then
            say "[skip $pi/$P_NR] $PTAG: dump already present ($(wc -c <"$ROOT/$P_DUMP") bytes) -- reducing it only (--force re-runs)"
        else
            [ -s "$ROOT/$P_DUMP" ] && say "[force] $PTAG: existing dump ($(wc -c <"$ROOT/$P_DUMP") bytes) will be overwritten"
            : >"$RUNLOG"
            LASTSHOW=0
            LASTN=""
            t0=$(date +%s)
            python3 "$ROOT/tools/host/box/boxstudy.py" --variant base \
                --strip-cells "$STRIP" --n-pml "$PML" --n-clean "$P_NCLEAN" \
                --n-guard "$p_g" --npz-out "$ROOT/$P_DUMP" >>"$RUNLOG" 2>&1 &
            CHILD=$!
            say "[run $pi/$P_NR] $PTAG launched pid $CHILD  $(date -u '+%H:%M:%S') UTC  log $OUT/settle_clearance_prod_g${p_g}.log"
            while kill -0 "$CHILD" 2>/dev/null; do
                sleep "$POLL"
                render_progress "$PTAG" "$P_NOMINAL" "$t0" "$P_STEPS"
            done
            wait "$CHILD"
            prc=$?
            CHILD=""
            [ -t 1 ] && printf '\n'
            P_ELAPSED=$(( $(date +%s) - t0 ))
            if [ "$prc" -ne 0 ]; then
                say "[prelude abort] $PTAG: boxstudy exited $prc after ${P_ELAPSED} s -- last lines:"
                tail -n 15 "$RUNLOG" 2>/dev/null | sed 's/^/        /'
                say "        phase 0 GATES NOTHING: the ladder below still runs and this"
                say "        failure is named in the table and in the STATUS line."
                p_gate="${p_gate}${p_gate:+; }$PTAG solve rc $prc"
                continue
            fi
            if [ ! -s "$ROOT/$P_DUMP" ]; then
                say "[prelude abort] $PTAG: run finished rc=0 but the dump is missing or empty: $ROOT/$P_DUMP"
                p_gate="${p_gate}${p_gate:+; }$PTAG dump missing"
                continue
            fi
            pct=0
            [ "$P_NOMINAL" -gt 0 ] && pct=$(( P_ELAPSED * 100 / P_NOMINAL ))
            prate=$(awk -v w="$P_ELAPSED" -v c="$P_CELLS" -v n="$P_STEPS" 'BEGIN { printf "%.4e", w / (c * n) }')
            say "[done $pi/$P_NR] $PTAG ${P_ELAPSED} s (nominal ${P_NOMINAL} s, ${pct}% of it, $prate s/cell-step) dump $(wc -c <"$ROOT/$P_DUMP") bytes"
            if [ "$P_ELAPSED" -gt "$P_BUDGET" ]; then
                say "  NOTE        wall ${P_ELAPSED} s exceeds the ${P_BUDGET} s budget -- re-check the machine load"
                p_gate="${p_gate}${p_gate:+; }$PTAG wall ${P_ELAPSED} s > budget ${P_BUDGET} s"
            fi
        fi

        # The row's OWN settling/budget lines, read and never recomputed -- plus
        # the BUDGET gate's trailing PASS/FAIL verdict, which the ladder never
        # needed (it reads rel= only) and phase 0 gates on.
        _pdrift="-"; _psetv="-"; _pbud="-"; _pbudv="-"
        if [ -f "$RUNLOG" ]; then
            _pdrift=$(grep -m1 '^SETTLE beta:' "$RUNLOG" 2>/dev/null | sed -n 's/.*|drift|\/|beta| = \([^ ]*\).*/\1/p')
            _psetv=$(grep -m1 '^SETTLE verdict:' "$RUNLOG" 2>/dev/null | sed -n 's/^SETTLE verdict: \([A-Za-z]*\).*/\1/p')
            _pbud=$(grep -m1 '^BUDGET ' "$RUNLOG" 2>/dev/null | sed -n 's/.* rel=\([^ ]*\).*/\1/p')
            _pbudv=$(grep -m1 '^BUDGET ' "$RUNLOG" 2>/dev/null | sed -n 's/.* tol=[^ ]* \([A-Za-z]*\).*/\1/p')
            [ -n "$_pdrift" ] || _pdrift="-"
            [ -n "$_psetv" ] || _psetv="-"
            [ -n "$_pbud" ] || _pbud="-"
            [ -n "$_pbudv" ] || _pbudv="-"
        else
            p_gate="${p_gate}${p_gate:+; }$PTAG no log"
        fi
        case "$_psetv" in
            PASS) : ;;
            *) p_gate="${p_gate}${p_gate:+; }$PTAG settle gate $_psetv" ;;
        esac
        awk -v d="$_pdrift" -v tol="$SETTLE_TOL" 'BEGIN { exit !(d + 0 > tol) }' \
            && p_gate="${p_gate}${p_gate:+; }$PTAG drift $_pdrift > $SETTLE_TOL"
        case "$_pbudv" in
            PASS) : ;;
            *) p_gate="${p_gate}${p_gate:+; }$PTAG budget gate $_pbudv" ;;
        esac

        say "[reduce $pi/$P_NR] $PTAG ny $P_NY strip $P_J0 $P_J1 -> $RED"
        python3 "$ROOT/tools/host/box/settle_reduce.py" --warm "$WARM" --acc "$ACC" \
            --tag "$PTAG" --ny "$P_NY" --nz "$NZ" --k-strip "$K_STRIP" --strip "$P_J0" "$P_J1" \
            "$ROOT/$P_DUMP" 2>&1 | tee -a "$RED" \
            | sed -E 's/ pair3_[A-Za-z0-9_]*=[^ ]*//g'   # echo only: reduce file keeps them
        prrc=${PIPESTATUS[0]}
        if [ "$prrc" -ne 0 ]; then
            say "[prelude abort] $PTAG: settle_reduce.py exited $prrc -- the row is left out of the table"
            p_gate="${p_gate}${p_gate:+; }$PTAG reduce rc $prrc"
            continue
        fi
        p_rows=$(( p_rows + 1 ))
        printf 'CLEAR tag=%s nc=%d mm=%s ny=%d j0=%d j1=%d cells=%d nsteps=%d drift_rel=%s sette_verdict=%s budget_rel=%s wall_s=%s\n' \
            "$PTAG" "$P_NCLEAN" "$(mm_of "$P_NCLEAN")" "$P_NY" "$P_J0" "$P_J1" "$P_CELLS" "$P_STEPS" \
            "$_pdrift" "$_psetv" "$_pbud" "${P_ELAPSED:-skip}" >>"$RED"
        printf '# NOTE %s: the SETTLE2 pair3_* values above are SUPPRESSED and not quoted -- settle_reduce.py:98 hardcodes a 48-cell y slice, which is the full transverse plane only at ny 48, so at ny %s it is a different off-centre estimator.\n' \
            "$PTAG" "$P_NY" >>"$RED"
    done
fi
RUNLOG=""

i=0
for NC in $NCS; do
    i=$(( i + 1 ))
    TAG="nc${NC}"
    NY=$(( 12 + 2 * NC ))
    J0=$NC
    J1=$(( NC + STRIP ))
    CELLS=$(cells_of "$NC")
    NOMINAL=$(secs_of "$CELLS" "$NSTEP")
    BUDGET="$(awk -v n="$NOMINAL" 'BEGIN{printf "%d", 1.35*n}')"
    DUMP="$OUT/dump_box_clear_nc${NC}_g${GUARD}.npz"
    RUNLOG="$ROOT/$OUT/settle_clearance_${TAG}.log"
    ELAPSED=""

    say ""
    say "----------------------------------------------------------------"
    say "[row $i/$NRUN] $TAG  n_clean $NC  clearance $(mm_of "$NC") mm  ny $NY = 12 + 2*$NC"
    say "             strip    nodes $J0..$J1 (inclusive), k_strip $K_STRIP, nz $NZ, nx $NX"
    say "             cells    $CELLS   steps $WARM + $GUARD + $ACC = $NSTEP"
    say "             nominal  ${NOMINAL} s ($(hms "$NOMINAL"))   budget ${BUDGET} s"
    say "             dump     $DUMP"

    if ! disk_gate 120; then
        say "  NOTE        free disk on $OUT is ${DISK:-unknown} -- a dump is ~63 MB per row."
        say "              Continuing; the row will abort loudly if the write fails."
    fi

    if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ]; then
        say "[skip $i/$NRUN] $TAG: dump already present ($(wc -c <"$ROOT/$DUMP") bytes) -- reducing it only (--force re-runs)"
    else
        [ -s "$ROOT/$DUMP" ] && say "[force] $TAG: existing dump ($(wc -c <"$ROOT/$DUMP") bytes) will be overwritten"
        : >"$RUNLOG"
        LASTSHOW=0
        LASTN=""
        t0=$(date +%s)
        python3 "$ROOT/tools/host/box/boxstudy.py" --variant base \
            --strip-cells "$STRIP" --n-pml "$PML" --n-clean "$NC" $PEC \
            --n-guard "$GUARD" --npz-out "$ROOT/$DUMP" >>"$RUNLOG" 2>&1 &
        CHILD=$!
        say "[run $i/$NRUN] $TAG launched pid $CHILD  $(date -u '+%H:%M:%S') UTC  log $OUT/settle_clearance_${TAG}.log"
        while kill -0 "$CHILD" 2>/dev/null; do
            sleep "$POLL"
            render_progress "$TAG" "$NOMINAL" "$t0" "$NSTEP"
        done
        wait "$CHILD"
        rc=$?
        CHILD=""
        [ -t 1 ] && printf '\n'
        ELAPSED=$(( $(date +%s) - t0 ))
        if [ "$rc" -ne 0 ]; then
            say "[abort] $TAG: boxstudy exited $rc after ${ELAPSED} s -- last lines:"
            tail -n 15 "$RUNLOG" 2>/dev/null | sed 's/^/        /'
            say "        sweep stopped; fix the cause and re-run the same command --"
            say "        finished rows are skipped, this one is retried"
            fail=$rc
            break
        fi
        if [ ! -s "$ROOT/$DUMP" ]; then
            say "[abort] $TAG: run finished rc=0 but the dump is missing or empty: $ROOT/$DUMP"
            fail=1
            break
        fi
        pct=0
        [ "$NOMINAL" -gt 0 ] && pct=$(( ELAPSED * 100 / NOMINAL ))
        rate=$(awk -v w="$ELAPSED" -v c="$CELLS" -v n="$NSTEP" 'BEGIN { printf "%.4e", w / (c * n) }')
        say "[done $i/$NRUN] $TAG ${ELAPSED} s (nominal ${NOMINAL} s, ${pct}% of it, $rate s/cell-step) dump $(wc -c <"$ROOT/$DUMP") bytes"
        if [ "$ELAPSED" -gt "$BUDGET" ]; then
            say "  NOTE        wall ${ELAPSED} s exceeds the ${BUDGET} s budget -- re-check the machine load"
        fi
    fi

    # --- the run's OWN settling lines, carried into the table ----------------
    # Read, never recomputed: these strings are what boxstudy's _settle() and the
    # budget gate printed, and the table's drift/verdict columns are exactly them.
    # A skipped row whose log is gone gets "-", which is honest rather than invented.
    _drift="-"; _setv="-"; _bud="-"
    if [ -f "$RUNLOG" ]; then
        _drift=$(grep -m1 '^SETTLE beta:' "$RUNLOG" 2>/dev/null | sed -n 's/.*|drift|\/|beta| = \([^ ]*\).*/\1/p')
        _setv=$(grep -m1 '^SETTLE verdict:' "$RUNLOG" 2>/dev/null | sed -n 's/^SETTLE verdict: \([A-Za-z]*\).*/\1/p')
        _bud=$(grep -m1 '^BUDGET ' "$RUNLOG" 2>/dev/null | sed -n 's/.* rel=\([^ ]*\).*/\1/p')
        [ -n "$_drift" ] || _drift="-"
        [ -n "$_setv" ] || _setv="-"
        [ -n "$_bud" ] || _bud="-"
        if [ "$_setv" = "-" ]; then
            say "  NOTE        $TAG: no 'SETTLE verdict:' line in $OUT/settle_clearance_${TAG}.log"
            say "              (skipped row with no log, or an older boxstudy without --n-guard)."
            say "              The reduce numbers are still the dump's; the settledness is unknown."
        fi
    fi

    say "[reduce $i/$NRUN] $TAG ny $NY strip $J0 $J1 -> $RED"
    python3 "$ROOT/tools/host/box/settle_reduce.py" --warm "$WARM" --acc "$ACC" \
        --tag "$TAG" --ny "$NY" --nz "$NZ" --k-strip "$K_STRIP" --strip "$J0" "$J1" \
        "$ROOT/$DUMP" 2>&1 | tee -a "$RED" \
        | sed -E 's/ pair3_[A-Za-z0-9_]*=[^ ]*//g'   # echo only: reduce file keeps them
    rrc=${PIPESTATUS[0]}
    if [ "$rrc" -ne 0 ]; then
        say "[abort] $TAG: settle_reduce.py exited $rrc -- the row is left out of the table"
        fail=$rrc
        continue
    fi
    printf 'CLEAR tag=%s nc=%d mm=%s ny=%d j0=%d j1=%d cells=%d nsteps=%d drift_rel=%s sette_verdict=%s budget_rel=%s wall_s=%s\n' \
        "$TAG" "$NC" "$(mm_of "$NC")" "$NY" "$J0" "$J1" "$CELLS" "$NSTEP" \
        "$_drift" "$_setv" "$_bud" "${ELAPSED:-skip}" >>"$RED"
    printf '# NOTE %s: the SETTLE2 pair3_* values above are SUPPRESSED and not quoted -- settle_reduce.py:98 hardcodes a 48-cell y slice, which is the full transverse plane only at ny 48, so at ny %s it is a different off-centre estimator.\n' \
        "$TAG" "$NY" >>"$RED"
done

# --- summary -----------------------------------------------------------------
t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " clearance ladder finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(hms "$t_all"))"

if [ -s "$RED" ]; then
    say ""
    # settle_reduce.py prints only the FIRST line of each record with tag= (the
    # alpha/taper SETTLE line and the second MODEL line are untagged), so the tag
    # is carried forward here -- that is also why MODEL's amp_taper_pct and
    # SETTLE's amp_taper_pct must be keyed by [line, tag, key] and not by key
    # alone.  MODEL is deliberately NOT a column: its prediction assumes the ramp
    # ends where the window opens, which a guarded row contradicts by design.
    say "  tag   nc  mm    ny   strip   cells    nsteps   alpha_Np_m  taper_pct  ppm_guard  ppm_flux_ce2  drift_rel  settle  budget_rel  wall_s"
    awk -v flux="$REF_FLUX_CE2" -v pretags="$PRELUDE_TAGS" -v pny="$P_NY" '
        function f(v) { return (v == "" ? "-" : v) }
        BEGIN {
            n = split(flux, a, " "); for (i = 1; i < n; i += 2) F[a[i]] = a[i + 1]
            # phase-0 tags, so ONE table can name the two phases it mixes
            m = split(pretags, b, " "); for (i = 1; i <= m; i++) if (b[i] != "") PRE[b[i]] = 1
            did_p0 = 0; did_p1 = 0
        }
        {
            tgb = cur
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k)
                v = $i; sub(/^[^=]*=/, "", v)
                if (k == "tag") { tgb = v; cur = v }
                A[$1, tgb, k] = v
            }
            if ($1 == "CLEAR" && !(tgb in seen)) { seen[tgb] = 1; tag[++nrow] = tgb }
        }
        END {
            for (i = 1; i <= nrow; i++) {
                g = tag[i]
                if ((g in PRE) && !did_p0) {
                    printf "  --- PHASE 0 PRELUDE: PML y walls, ny %s (boxstudy base box, NOT production) ---\n", pny
                    did_p0 = 1
                } else if (!(g in PRE) && did_p0 && !did_p1) {
                    printf "  --- PHASE 1 LADDER: PEC y walls (ny 12 + 2*n_clean) ---\n"
                    did_p1 = 1
                }
                nc = A["CLEAR", g, "nc"]
                pg = A["TEM", g, "ppm"]
                pf = (nc in F) ? F[nc] : ""
                printf "%-5s %-3s %-5s %-4s %-7s %-8s %-8s %-11s %-10s %-10s %-13s %-10s %-7s %-11s %s\n",
                       g, f(nc), f(A["CLEAR", g, "mm"]), f(A["CLEAR", g, "ny"]),
                       f(A["CLEAR", g, "j0"]) ".." f(A["CLEAR", g, "j1"]),
                       f(A["CLEAR", g, "cells"]),
                       f((A["CLEAR", g, "nsteps"] != "") ? A["CLEAR", g, "nsteps"] : A["SETTLE", g, "nsteps"]),
                       f(A["SETTLE", g, "alpha_lin"]), f(A["SETTLE", g, "amp_taper_pct"]),
                       f(pg), f(pf),
                       f(A["CLEAR", g, "drift_rel"]), f(A["CLEAR", g, "sette_verdict"]),
                       f(A["CLEAR", g, "budget_rel"]), f(A["CLEAR", g, "wall_s"])
                printf "      ^ note %s: SETTLE2 pair3_* suppressed (not quoted) -- settle_reduce.py:98 hardcodes a 48-cell y slice = the full transverse plane only at ny 48, so at ny %s it is a different off-centre estimator\n", g, f(A["CLEAR", g, "ny"])
            }
        }
    ' "$RED" | tee -a "$LOG"

    # --- phase 0 readings, kept apart from the ladder's verdict --------------
    # keyed [line, tag, key] with the tag carried forward, exactly like the table:
    # SETTLE and TEM both carry alpha/taper-shaped names and must not be confused.
    p_val() {   # p_val <line> <tag> <key>
        awk -v ln="$1" -v want="$2" -v key="$3" '
            { for (i = 1; i <= NF; i++) if ($i ~ /^tag=/) { cur = substr($i, 5); break } }
            $1 != ln { next }
            cur != want { next }
            { for (i = 1; i <= NF; i++) if ($i ~ ("^" key "=")) { print substr($i, length(key) + 2); exit } }
        ' "$RED"
    }
    if [ "$PRELUDE_ON" = "0" ]; then
        say ""
        say "  PHASE 0 PRELUDE: skipped (default; PRELUDE=1 opts in) -- no phase-0 rows in this run."
    elif [ "$p_rows" -eq 0 ]; then
        say ""
        say "  PHASE 0 PRELUDE: no prelude row was reduced in this run -- nothing to read."
    else
        p_utag="prod_g0"
        p_gtag="prod_g$GUARD"
        p_uppm="$(p_val TEM "$p_utag" ppm)"
        p_gppm="$(p_val TEM "$p_gtag" ppm)"
        p_ualp="$(p_val SETTLE "$p_utag" alpha_lin)"
        p_galp="$(p_val SETTLE "$p_gtag" alpha_lin)"
        p_utap="$(p_val SETTLE "$p_utag" amp_taper_pct)"
        p_gtap="$(p_val SETTLE "$p_gtag" amp_taper_pct)"
        say ""
        say "  PHASE 0 PRELUDE -- boxstudy's base box (NOT the production box), asked its own"
        say "  question: does the guard transfer measured on the ny-12 ladder box also appear at ny $P_NY (PML y walls,"
        say "  strip nodes $P_J0..$P_J1, $P_CELLS cells)?  Both rows are the SAME box; only the"
        say "  guard differs.  Read from $RED:"
        printf '  %-9s %-13s %-12s %-10s %s\n' "tag" "ppm_guard" "alpha_Np_m" "taper_pct" "guard" | tee -a "$LOG"
        printf '  %-9s %-13s %-12s %-10s %s\n' "$p_utag" "${p_uppm:--}" "${p_ualp:--}" "${p_utap:--}" "off" | tee -a "$LOG"
        printf '  %-9s %-13s %-12s %-10s %s\n' "$p_gtag" "${p_gppm:--}" "${p_galp:--}" "${p_gtap:--}" "on ($GUARD)" | tee -a "$LOG"
        # the same two factors the ladder reads, plus the PEC reference pair for scale
        p_transfer="$(awk -v a0="$p_ualp" -v a1="$p_galp" -v t0="$p_utap" -v t1="$p_gtap" \
            -v ra0="$REF_ANCHOR_U_ALPHA" -v ra1="$REF_ANCHOR_ALPHA" \
            -v rt0="$REF_ANCHOR_U_TAPER" -v rt1="$REF_ANCHOR_TAPER" '
            function fak(v0, v1) {
                if (v0 == "" || v1 == "") return "?"
                x = v0 + 0; y = v1 + 0
                if (y == 0) return "?"
                if (x < 0) x = -x
                if (y < 0) y = -y
                return sprintf("%.1f", x / y)
            }
            BEGIN {
                fa = fak(a0, a1); ft = fak(t0, t1)
                ra = fak(ra0, ra1); rt = fak(rt0, rt1)
                printf "  alpha factor  |a(off)| / |a(on)|     = %5s x   (PEC ladder box, rule 2: %s x)\n", fa, ra
                printf "  taper factor   t(off) / t(on)       = %5s x   (PEC ladder box:            %s x)\n", ft, rt
                both10 = (fa != "?" && ft != "?" && fa + 0 >= 10 && ft + 0 >= 10)
                any2   = (fa == "?" || ft == "?" || fa + 0 < 2 || ft + 0 < 2)
                if (both10) printf "  [T1/T2/T3]    TRANSFERS: both alpha and taper lose >= 10x at ny 60, as on the ladder.\n"
                else if (any2) printf "  [T1/T2/T3]    DOES NOT TRANSFER: at least one of alpha/taper loses < 2x at ny 60.\n"
                else printf "  [T1/T2/T3]    IN BETWEEN: not >= 10x on both, not < 2x on either.\n"
            }')"
        printf '%s\n' "$p_transfer" | tee -a "$LOG"
        if [ -n "$p_gate" ]; then
            say "  PROVISIONAL   phase 0 did not run clean: $p_gate"
            say "                The T1/T2/T3 reading above is provisional: a failed gate is not a"
            say "                measurement, and nothing is substituted for a missing row."
        else
            say "  gates         settle != PASS, drift > $SETTLE_TOL, budget != PASS, wall > budget:"
            say "                none fired on either prelude row."
        fi
        say "  [T4]          pre-declared control: the phase-0 guarded ppm should agree with the"
        say "                recorded production-box TEM baseline to within $TARGET ppm."
        if [ -n "$PRELUDE_BASE_PPM" ]; then
            p_t4="$(awk -v m="$p_gppm" -v b="$PRELUDE_BASE_PPM" -v t="$TARGET" 'BEGIN{
                if (m == "") { print "cannot fire: the guarded ppm above is unreadable"; exit }
                d = (m + 0) - (b + 0); if (d < 0) d = -d
                printf "%s ppm vs base %s ppm -> |diff| %.3f ppm", m, b, d
                if (d <= t + 0) printf " (inside tol: T4 HOLDS)\n"
                else printf " (OUTSIDE tol: T4 FAILS -- this box does not reproduce the recorded baseline)\n"
            }')"
            say "                T4: $p_t4"
        else
            say "                T4: cannot fire: no recorded production-box TEM baseline supplied"
            say "                    (set PRELUDE_BASE_PPM=<ppm>).  No number is invented for it."
        fi
        say "  note          the phase-1 verdict below reads ONLY the ladder rows (phase-0 tags are"
        say "                excluded from it); ppm_flux_ce2 stays provenance in both phases (rule 3)."
    fi

    say ""
    say "  like-for-like anchor row -- SAME box, SAME reducer, guard off vs guard on.  This is"
    say "  the delta the ladder is measured against (rule 2), read from the reduce file on disk:"
    printf '  %-6s %-3s %-5s %-14s %-10s %-8s %s\n' \
        "tag" "nc" "mm" "ppm_unguarded" "ppm_guard" "delta" "source" | tee -a "$LOG"
    if [ -n "$ANCHOR_U_PPM" ] && [ -n "$ANCHOR_G_PPM" ]; then
        printf '  %-6s %-3s %-5s %-14s %-10s %-8s %s\n' \
            "anc$ANCHOR_NC" "$ANCHOR_NC" "$(mm_of "$ANCHOR_NC")" \
            "$ANCHOR_U_PPM" "$ANCHOR_G_PPM" "$ANCHOR_DELTA_PPM" "$ANCHOR_RED" | tee -a "$LOG"
    else
        printf '  %-6s %-3s %-5s %-14s %-10s %-8s %s\n' \
            "anc$ANCHOR_NC" "$ANCHOR_NC" "$(mm_of "$ANCHOR_NC")" "-" "-" "-" \
            "$ANCHOR_RED (MISSING)" | tee -a "$LOG"
        say "  note          no readable 'TEM ... tag=$ANCHOR_U_TAG' / 'tag=$ANCHOR_G_TAG' ppm pair in"
        say "                $ANCHOR_RED -- the like-for-like delta is unknown, and nothing is"
        say "                substituted for it (a CE2 magnitude is not a substitute)."
    fi

    say ""
    say "  strip         the y node range handed to settle_reduce.py -- INCLUSIVE, j0..j1 = nc..nc+$STRIP"
    say "  nsteps        the RECORD, warm $WARM + guard $GUARD + acc $ACC.  The reduce's own SETTLE"
    say "                line says $(( WARM + ACC )): the reducer does not know about the guard"
    say "  taper_pct     |E| loss over the span, pairing (i) -- the diagnostic, not the answer"
    say "  ppm_guard     settle_reduce.py TEM beta vs k0 on THIS row -- the ONLY estimator the"
    say "                verdict reads, on both the guarded rows and the unguarded anchor"
    say "  ppm_flux_ce2  flux_est.py CE2 at that n_clean, for provenance only: different amplitude,"
    say "                window, fit AND box.  No delta is taken from it (rule 3)."
    say "  drift_rel     the solver's beta half-window split, |b1-b2|/|b|; tol = $SETTLE_TOL"

    # --- the verdict, applied to the numbers that just landed ----------------
    say ""
    # shellcheck disable=SC2016
    awk -v target="$TARGET" -v anchor_nc="$ANCHOR_NC" -v anchor_ppm="$ANCHOR_G_PPM" \
        -v anchor_u="$ANCHOR_U_PPM" -v anchor_d="$ANCHOR_DELTA_PPM" \
        -v anchor_src="$ANCHOR_RED" \
        -v anchor_mm="$(mm_of "$ANCHOR_NC")" -v pretags="$PRELUDE_TAGS" '
        function f(v) { return (v == "" ? "-" : v) }
        function abs(x) { return (x < 0) ? -x : x }
        BEGIN {
            T = target + 0.0
            AV = anchor_ppm + 0.0
            have_anchor = (anchor_ppm != "" && anchor_u != "")
            m = split(pretags, b, " "); for (i = 1; i <= m; i++) if (b[i] != "") PRE[b[i]] = 1
        }
        {
            tgb = cur
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k)
                v = $i; sub(/^[^=]*=/, "", v)
                if (k == "tag") { tgb = v; cur = v }
                A[$1, tgb, k] = v
            }
            if ($1 == "CLEAR" && !(tgb in PRE) && !(tgb in seen)) { seen[tgb] = 1; ord[++nrow] = tgb }
        }
        END {
            if (have_anchor)
                printf "  [anchor]  nc%s (%s mm), SAME box, SAME reducer, guard off -> on:\n            unguarded %s ppm -> guarded %s ppm, delta %s ppm\n            source: %s (its TEM tag lines)\n", \
                       anchor_nc, anchor_mm, anchor_u, anchor_ppm, anchor_d, anchor_src
            else
                printf "  [anchor]  nc%s (%s mm): no like-for-like unguarded/guarded TEM pair\n            readable in %s -- the anchor delta is UNKNOWN and no number is\n            substituted for it (rule 2).\n", \
                       anchor_nc, anchor_mm, anchor_src

            if (nrow == 0) {
                printf "  [rows]    NONE: nothing was reduced, so nothing is read.\n"
                exit
            }

            nvalid = 0
            for (i = 1; i <= nrow; i++) {
                g = ord[i]
                p = A["TEM", g, "ppm"]
                if (p == "" || p == "-") {
                    printf "  [invalid] %s: no TEM ppm line (settle_reduce failed on this dump).\n", g
                    continue
                }
                valid[++nvalid] = g; P[g] = p + 0.0
                if (abs(P[g]) <= T) n_inside++
                dr = A["CLEAR", g, "drift_rel"]
                if (dr == "-" || dr == "") unsettled[g] = 1
                else if (dr + 0.0 > 0.01) unsettled[g] = 1
            }

            printf "  [rows]    "
            for (i = 1; i <= nvalid; i++) {
                g = valid[i]
                printf "%s %+.1f ppm (%s mm, %s)%s ", g, P[g], A["CLEAR", g, "mm"], \
                       (abs(P[g]) <= T ? "inside" : "outside"), (i < nvalid ? " |" : "")
            }
            printf "\n"

            anyun = 0
            for (i = 1; i <= nvalid; i++) if (valid[i] in unsettled) anyun = 1

            if (nvalid == 0) {
                printf "  [reading] VOID: no row produced a readable ppm (rule 0) -- nothing\n"
                printf "            about clearance is read from this run.\n"
            } else {
                if (have_anchor) {
                    printf "  [parity]  ppm_rung - anchor, tolerance %s ppm (rule 2b):\n", target
                    for (i = 1; i <= nvalid; i++) {
                        g = valid[i]
                        dg = P[g] - AV
                        printf "            %-6s %+.1f ppm   |diff| %s %s%s\n", \
                               g, dg, (abs(dg) <= T ? "<=" : ">"), target, \
                               ((g in unsettled) ? "   (UNSETTLED: not quotable, rule 1)" : "")
                    }
                } else {
                    printf "  [parity]  not computed: there is no same-reducer anchor to compare\n"
                    printf "            against (rule 2), so no rung is called equal to one.\n"
                }

                narrowest = valid[1]
                printf "  [reading] measured facts, no floor verdict attached (rule 4):\n"
                printf "            narrowest rung %s (%s mm) reads %+.1f ppm, i.e. %s |ppm| <= %s on k0;\n", \
                       narrowest, A["CLEAR", narrowest, "mm"], P[narrowest], \
                       (abs(P[narrowest]) <= T ? "inside" : "outside"), target
                printf "            %d of %d rung(s) inside |ppm| <= %s on k0;\n", \
                       n_inside, nvalid, target
                if (have_anchor)
                    printf "            the same-reducer guard effect at nc%s is %s ppm (%s -> %s);\n", \
                           anchor_nc, anchor_d, anchor_u, anchor_ppm
                printf "            that is the effect size any clearance claim here has to be made\n"
                printf "            against.  What sits below %s mm is not measured by these\n", \
                       A["CLEAR", narrowest, "mm"]
                printf "            rungs (rule 5).\n"
            }

            printf "  [settled] "
            for (i = 1; i <= nvalid; i++) {
                g = valid[i]; dr = A["CLEAR", g, "drift_rel"]
                printf "%s=%s(%s) ", g, ((g in unsettled) ? "UNSETTLED/UNKNOWN" : "settled"), dr
            }
            printf "\n"
            if (anyun)
                printf "             At least one row is at or above MS_SETTLE_TOL (or has no drift\n             line): its ppm may be printed but not quoted (rule 1).\n"
            else
                printf "             Every row is inside MS_SETTLE_TOL (rule 1): the records are\n             settled at this geometry, so the ppm column is quotable.\n"
        }
    ' "$RED" | tee -a "$LOG"

    say ""
    say "  reduce file  $RED"
    say "  row logs     $OUT/settle_clearance_nc<NC>.log"
fi

# phase 0 never touches $fail: it gates nothing.  Its own outcome is reported
# separately, so a skipped or failed prelude can never masquerade as a ladder result.
if [ "$PRELUDE_ON" != "1" ]; then
    P_STATUS=" -- prelude skipped (PRELUDE=0)"
elif [ "$p_rows" -lt "$P_NR" ]; then
    P_STATUS=" -- prelude INCOMPLETE ($p_rows/$P_NR rows; $p_gate)"
elif [ -n "$p_gate" ]; then
    P_STATUS=" -- prelude $p_rows/$P_NR rows, GATE FAIL: $p_gate (phase 0 gates nothing; ladder rc unchanged)"
else
    P_STATUS=" -- prelude $p_rows/$P_NR rows, settle+budget gates PASS"
fi

if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $RED$P_STATUS"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG$P_STATUS"
fi
say "================================================================"
exit "$fail"
