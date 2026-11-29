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
#
# Files (under $CLEARANCE_OUT):
#   settle_clearance.log            this script's narrative
#   settle_clearance_reduce.txt     SETTLE/MODEL/TEM blocks per dump + one CLEAR line
#   settle_clearance_nc<NC>.log     full child stdout/stderr of that row
#   dump_box_clear_nc<NC>_g<G>.npz  the dumps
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
        "  CLEARANCE_TARGET_PPM  |ppm| target for the verdict, default 100"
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
    say ""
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
        "$ROOT/$DUMP" 2>&1 | tee -a "$RED"
    rrc=${PIPESTATUS[0]}
    if [ "$rrc" -ne 0 ]; then
        say "[abort] $TAG: settle_reduce.py exited $rrc -- the row is left out of the table"
        fail=$rrc
        continue
    fi
    printf 'CLEAR tag=%s nc=%d mm=%s ny=%d j0=%d j1=%d cells=%d nsteps=%d drift_rel=%s sette_verdict=%s budget_rel=%s wall_s=%s\n' \
        "$TAG" "$NC" "$(mm_of "$NC")" "$NY" "$J0" "$J1" "$CELLS" "$NSTEP" \
        "$_drift" "$_setv" "$_bud" "${ELAPSED:-skip}" >>"$RED"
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
    awk -v flux="$REF_FLUX_CE2" '
        function f(v) { return (v == "" ? "-" : v) }
        BEGIN { n = split(flux, a, " "); for (i = 1; i < n; i += 2) F[a[i]] = a[i + 1] }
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
            }
        }
    ' "$RED" | tee -a "$LOG"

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
        -v anchor_mm="$(mm_of "$ANCHOR_NC")" '
        function f(v) { return (v == "" ? "-" : v) }
        function abs(x) { return (x < 0) ? -x : x }
        BEGIN {
            T = target + 0.0
            AV = anchor_ppm + 0.0
            have_anchor = (anchor_ppm != "" && anchor_u != "")
        }
        {
            tgb = cur
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k)
                v = $i; sub(/^[^=]*=/, "", v)
                if (k == "tag") { tgb = v; cur = v }
                A[$1, tgb, k] = v
            }
            if ($1 == "CLEAR" && !(tgb in seen)) { seen[tgb] = 1; ord[++nrow] = tgb }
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

if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $RED"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
