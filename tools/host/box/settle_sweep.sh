#!/usr/bin/env bash
# settle_sweep.sh -- is the x-flux taper of the base PEC dump a SETTLING artefact?
#
# THE QUESTION
#   temp/box_width/dump_box_base_pec.npz (strip 12, n_pml 6, n_clean 18, ny 48,
#   PEC y walls, warm 2400 + acc 1350) shows a 15.13 % drop of S_x between the
#   first and last station and a 7.88 % drop of |E| over the 108 mm span, with
#   ln|S_x| very nearly QUADRATIC in x (c1 +9.517719e-02 1/m, c2 -1.445341e+01
#   1/m^2; the flux is flat at BOTH ends and steepest mid-span).  A genuine
#   linear loss is a straight line in ln|S|; a parabola is what an UNFINISHED
#   TURN-ON looks like, because the drive is ramped in
#   (emfit/studies.py:3806-3808)
#
#       ramp      = min(1.0, (n + 1) / max(n_warm, 1))
#       drive_now = drive * ramp * sin(2*pi*f0*n*dt)
#
#   and the accumulation window opens at exactly n = n_warm (studies.py:3838).
#   A station lagged tau steps samples that ramp tau steps late, so its ramp
#   finishes at n = n_warm + tau > n_warm: the accumulation window never sees a
#   fully settled drive, for ANY n_warm.  Its window-mean amplitude is short by
#
#       deficit(tau) ~ tau*(tau-1) / (2 * n_warm * acc)        (tau < acc)
#
#   i.e. by an amount QUADRATIC in tau, hence in x -- and, at fixed acc,
#   proportional to 1/n_warm.  That 1/n_warm law is the test this script runs:
#
#       taper ~ 1/WARM     -> the taper is the ramp, not the line
#       taper flat in WARM -> a real x-dependent sink; the ramp is innocent
#
#   At this geometry the model predicts (v = c0, acc = 1350 held):
#       WARM 2400 -> 7.81 %   (dump: 7.88 %)    WARM 4800  -> 4.28 %
#       WARM 9600 -> 1.98 %                     WARM 19200 -> 1.04 %
#
# WHY EXACTLY THESE ROWS
#   * ONLY WARM varies.  Geometry, nx, nz, ny, strip, PML, source, f, dt and
#     --pec-walls are held, because the dump under test IS this geometry
#     (ny = n_strip + 2*n_clean = 48, 696960 cells): every column of the table is
#     then comparable to the recorded baseline at warm 2400, and a WARM of 12
#     cells / n_pml 6 / n_clean 18 box keeps the row cheap (see COST).
#   * ACC stays 1350 for every row.  Both reasons are load-bearing:
#       (1) the prediction is taper ~ 1/(WARM*ACC), so holding ACC makes the
#           four rows a clean 1/WARM ladder; growing ACC as well would move two
#           variables at once and a taper that then fell would not say which one
#           did it;
#       (2) 1350 steps is exactly 4.000000 RF periods (f*dt*acc = 4.000000), so
#           the phasor sits on an integer DFT bin.  Detuning ACC leaks: a
#           622-sample window here is 1.843 periods and returns a -6.99 %
#           "taper", i.e. pure leakage.  Do not change ACC in this script.
#   * 19200 is the last row because it is the first doubling that should put the
#     taper below 1 % while still costing under 3 h.
#
# WHY boxstudy IS DRIVEN THROUGH A python -c WRAPPER
#   boxstudy.py holds the two numbers as module globals only -- WARM = 2400 and
#   ACC = 1350 at tools/host/box/boxstudy.py:120-121 -- and its argument parser
#   (boxstudy.py:345-430) has NO --warm / --acc switch.  The values are read at
#   call time (boxstudy.py:635,
#   `warm, acc = _sc("warm-up steps", WARM), _sc("accumulation steps", ACC)`), so
#   setting the module attributes before main() is enough and no edit to
#   boxstudy.py is needed.  Consequence, stated plainly: this sweep CANNOT go
#   through tools/recorded_run.py, because that tool replays a spec
#   (solves/specs/*.json) and no spec carries a warm/acc pair.  The wrapper IS
#   the provenance: the exact command is printed by --dry-run, and the run's own
#   log lines (nsteps = warm + acc) land in $LOG.
#
# COST (measured, not guessed)
#   696960 cells at 0.43952 s/step -- pec48: elapsed 1648.1934659481049 s for
#   3750 steps, temp/box_width/pec_sidewall.log:2503.  WARM+ACC steps:
#        3750 -> 1648 s ~  27 min      6150 -> 2703 s ~  45 min
#       10950 -> 4813 s ~  80 min     20550 -> 9032 s ~ 151 min
#   SERIAL TOTAL ~ 18196 s ~ 303 min ~ 5.1 h.  Left serial on purpose: the
#   solver's resident set per run has never been measured and this box reported
#   4.6 GiB free memory when pec48 ran, so four concurrent 871200-cell-class jobs
#   are an unquantified risk, and a sweep that dies of OOM at hour 4 is worse
#   than one that takes 5 h.  For parallelism, measure the RSS of ONE run first,
#   then launch the same four commands in separate shells -- the rows are
#   independent and their order does not matter.
#
# Progress: the solve appends to $LOG, so watch it live in a second shell with
#     tail -f temp/box_width/settle_sweep.log
# Re-running is cheap: a dump already on disk (and non-empty) is skipped and only
# re-reduced, so an interrupted sweep resumes where it stopped.
#
# Usage:  bash tools/host/box/settle_sweep.sh [--dry-run] [--force]
#   --dry-run   print the exact solve + reduce commands for every row, run nothing
#   --force     re-run even if a dump is already on disk (overwrites it)
# Env:    SETTLE_OUT   output dir, default temp/box_width
#         SETTLE_WARM  space-separated WARM list, default "2400 4800 9600 19200"

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                          # repository root
OUT="${SETTLE_OUT:-temp/box_width}"
LOG="$ROOT/$OUT/settle_sweep.log"
RED="$ROOT/$OUT/settle_sweep_reduce.txt"
WARMS="${SETTLE_WARM:-2400 4800 9600 19200}"

usage() {
    printf '%s\n' \
        "usage: bash tools/host/box/settle_sweep.sh [--dry-run] [--force]" \
        "  --dry-run   print the exact commands (solve + reduce) for every row, run nothing" \
        "  --force     re-run even if a dump is already present" \
        "  SETTLE_OUT  output dir, default temp/box_width" \
        "  SETTLE_WARM WARM list, default 2400 4800 9600 19200"
}

DRY=0
FORCE=0
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY=1 ;;
        --force)   FORCE=1 ;;
        -h|--help) usage; exit 0 ;;
        *)
            printf '[usage] FATAL: unknown argument: %s\n' "$arg" >&2
            usage >&2
            exit 2
            ;;
    esac
done

mkdir -p "$ROOT/$OUT"
cd "$ROOT" || exit 2          # every path below is relative to the root

# --- the one moving part, and everything that is held ------------------------
ACC=1350                                # held: 4.000000 RF periods, on-bin
W=12                                    # strip cells, held
PML=6                                   # x-face PML cells, held
NC=18                                   # clearance cells, held
PEC="--pec-walls"                       # lateral BC, held (this is the box under test)
SPEC_PER_STEP=0.43952                   # s/step at 696960 cells (pec48, measured)
BASE_DUMP="$OUT/dump_box_base_pec.npz"  # the recorded warm-2400 baseline
REF_ALPHA=0.802272                      # Np/m, pairing (i), that baseline
REF_TAPER=7.876277                      # % amplitude over the span, same dump
REF_DEFICIT=15.132197                   # % flux over the span, same dump
REF_C2=-14.453412                       # 1/m^2, ln|S| quadratic, same dump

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
if [ -n "$PP_ADDED" ]; then
    export PYTHONPATH
fi

if [ "$DRY" -eq 1 ]; then
    say() { printf '%s\n' "$*"; }
else
    say() { printf '%s\n' "$*" | tee -a "$LOG"; }
fi

say "================================================================"
say " SETTLING SWEEP: does the x-flux taper scale as 1/WARM?   $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " root    $ROOT"
say " pythonpath  ${PP_ADDED:-not touched}"
say " out     $OUT"
say " log     $LOG"
say " reduce  $RED"
say " rows    WARM = $WARMS   (ACC held at $ACC = 4.000000 RF periods)"
say " held    strip $W, n_pml $PML, n_clean $NC, $PEC -> ny 48, 696960 cells, nz 33, nx 440"
say "         base geometry, so every row is comparable to $BASE_DUMP"
say " ramp    emfit/studies.py:3806-3808  +  accumulation start emfit/studies.py:3838"
say " test    taper ~ 1/WARM -> settling;   taper flat in WARM -> a real sink"
say " baseline warm 2400 (recorded): alpha ${REF_ALPHA} Np/m, taper ${REF_TAPER} %,"
say "         deficit ${REF_DEFICIT} %, c2 ${REF_C2} 1/m^2"

# --- preflight: fail fast, BEFORE the first 27-minute run --------------------
# No git here on purpose: this sweep does not use tools/recorded_run.py (see the
# header), so python3 is the only requirement.
if ! command -v python3 >/dev/null 2>&1; then
    if [ "$DRY" -eq 1 ]; then
        say "[preflight] WARNING: python3 not on PATH (dry run: reported, not fatal)"
    else
        say "[preflight] FATAL: python3 not on PATH -- nothing was run."
        exit 2
    fi
fi
if [ ! -f "$ROOT/tools/host/box/boxstudy.py" ]; then
    say "[abort] boxstudy.py missing under $ROOT/tools/host/box"
    say " STATUS  FAILED (rc 1)"
    exit 1
fi
say "  preflight   python3 $(python3 -V 2>&1)"
MEM="$(awk '/^MemAvailable:/ {printf "%.1f GiB free mem", $2/1048576}' /proc/meminfo 2>/dev/null)"
DISK="$(df -Pk . 2>/dev/null | awk 'NR==2 {printf "%.1f GiB free disk", $4/1048576}')"
say "  machine     nproc $(nproc 2>/dev/null || echo '?')${MEM:+   $MEM}${DISK:+   $DISK}"
say "================================================================"

NRUN=0
for WARM in $WARMS; do NRUN=$((NRUN + 1)); done

if [ "$DRY" -eq 1 ]; then
    say ""
    say "[dry-run] nothing was executed.  The rows WOULD be:"
    for WARM in $WARMS; do
        DUMP="$OUT/dump_settle_w${WARM}.npz"
        NSTEP=$((WARM + ACC))
        NOMINAL="$(awk -v n="$NSTEP" -v s="$SPEC_PER_STEP" 'BEGIN{printf "%d", n*s}')"
        say ""
        say "  --- WARM $WARM  (nsteps $NSTEP, nominal ${NOMINAL} s ~ $((NOMINAL / 60)) min) ---"
        if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ]; then
            say "      dump on disk ($(wc -c <"$ROOT/$DUMP") bytes): the solve WOULD be skipped"
        else
            printf '      python3 -c %q >>%q 2>&1\n' \
"import sys; sys.path.insert(0, '$ROOT/tools/host/box'); import boxstudy as b; b.WARM=$WARM; b.ACC=$ACC; sys.argv=['boxstudy','--variant','base','--strip-cells','$W','--n-pml','$PML','--n-clean','$NC','$PEC','--npz-out','$ROOT/$DUMP']; raise SystemExit(b.main())" \
                "$LOG"
        fi
        printf '      python3 %q --warm %s --acc %s --tag w%s --ny 48 %q | tee -a %q\n' \
            "$ROOT/tools/host/box/settle_reduce.py" "$WARM" "$ACC" "$WARM" "$ROOT/$DUMP" "$RED"
    done
    say ""
    say "[dry-run] expected model taper (v = c0, ACC $ACC): 7.81 / 4.28 / 1.98 / 1.04 percent"
    say "[dry-run] serial total ~ 18196 s ~ 303 min ~ 5.1 h at ${SPEC_PER_STEP} s/step"
    say "================================================================"
    say " STATUS  ok (dry run -- nothing run)"
    exit 0
fi

: >"$RED"
fail=0
t_all0=$(date +%s)
i=0

for WARM in $WARMS; do
    i=$((i + 1))
    TAG="w${WARM}"
    DUMP="$OUT/dump_settle_${TAG}.npz"
    NSTEP=$((WARM + ACC))
    NOMINAL="$(awk -v n="$NSTEP" -v s="$SPEC_PER_STEP" 'BEGIN{printf "%d", n*s}')"
    BUDGET="$(awk -v n="$NOMINAL" 'BEGIN{printf "%d", 1.35*n}')"
    ELAPSED=""

    say ""
    say "----------------------------------------------------------------"
    say "[row $i/$NRUN] $TAG  WARM $WARM + ACC $ACC = $NSTEP steps   nominal ${NOMINAL} s ~ $((NOMINAL / 60)) min"
    say "              dump $DUMP"

    if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ]; then
        say "[skip $i/$NRUN] $TAG: dump already present ($(wc -c <"$ROOT/$DUMP") bytes) -- reducing it only (--force re-runs)"
    else
        [ -s "$ROOT/$DUMP" ] && say "[force] $TAG: existing dump ($(wc -c <"$ROOT/$DUMP") bytes) will be overwritten"
        say "[run $i/$NRUN] $TAG started $(date -u '+%H:%M:%S') eta ~${NOMINAL} s"
        t0=$(date +%s)
        python3 -c "import sys; sys.path.insert(0, '$ROOT/tools/host/box'); import boxstudy as b; b.WARM=$WARM; b.ACC=$ACC; sys.argv=['boxstudy','--variant','base','--strip-cells','$W','--n-pml','$PML','--n-clean','$NC','$PEC','--npz-out','$ROOT/$DUMP']; raise SystemExit(b.main())" >>"$LOG" 2>&1
        rc=$?
        ELAPSED=$(( $(date +%s) - t0 ))
        if [ "$rc" -ne 0 ]; then
            say "[abort] $TAG: boxstudy exited $rc after ${ELAPSED} s -- last lines:"
            tail -n 15 "$LOG" 2>/dev/null | sed 's/^/        /'
            fail=$rc
            continue
        fi
        if [ ! -s "$ROOT/$DUMP" ]; then
            say "[abort] $TAG: run finished rc=0 but the dump is missing or empty: $ROOT/$DUMP"
            fail=1
            continue
        fi
        pct=0
        [ "$NOMINAL" -gt 0 ] && pct=$(( ELAPSED * 100 / NOMINAL ))
        say "[done $i/$NRUN] $TAG ${ELAPSED} s (nominal ${NOMINAL} s, ${pct}% of nominal) dump $(wc -c <"$ROOT/$DUMP") bytes"
        if [ "$ELAPSED" -gt "$BUDGET" ]; then
            say "  NOTE        wall ${ELAPSED} s exceeds the ${BUDGET} s budget -- re-check the machine load"
        fi
    fi

    say "[reduce $i/$NRUN] $TAG -> $RED"
    python3 "$ROOT/tools/host/box/settle_reduce.py" --warm "$WARM" --acc "$ACC" \
        --tag "$TAG" --ny 48 "$ROOT/$DUMP" 2>&1 | tee -a "$RED"
    rrc=${PIPESTATUS[0]}
    if [ "$rrc" -ne 0 ]; then
        say "[abort] $TAG: settle_reduce.py exited $rrc -- the row is left out of the table"
        fail=$rrc
        continue
    fi
    if [ -n "$ELAPSED" ]; then
        printf 'WALL tag=%s seconds=%d nsteps=%d\n' "$TAG" "$ELAPSED" "$NSTEP" >>"$RED"
    fi
done

t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " sweep finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(( t_all / 60 )) min $(( t_all % 60 )) s)"

if [ -s "$RED" ]; then
    say ""
    # Twelve plain, space-separated columns, one line per row.  settle_reduce.py
    # prints only the FIRST line of each record with tag= (SETTLE/MODEL carry
    # their numbers on a second, untagged line), so the tag is carried forward
    # here -- keying every line on its own tag= would file the numbers under "".
    say "  tag     warm   nsteps  alpha_Np_m  taper_pct  deficit_pct  c2_1_m2  model_pct  meas_over_model  ppm  drift_ppm  wall_s"
    awk '
        function f(v) { return (v == "" ? "-" : v) }
        {
            tgb = cur
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k)
                v = $i; sub(/^[^=]*=/, "", v)
                if (k == "tag") { tgb = v; cur = v }
                A[$1, tgb, k] = v
            }
            if ($1 == "SETTLE" && !(tgb in seen)) { seen[tgb] = 1; tag[++n] = tgb }
        }
        END {
            for (i = 1; i <= n; i++) {
                g = tag[i]
                mt = A["MODEL", g, "amp_taper_pct"] + 0.0
                st = A["SETTLE", g, "amp_taper_pct"] + 0.0
                rt = (mt != 0.0 ? sprintf("%.4f", st / mt) : "n/a")
                printf "%s %s %s %s %s %s %s %s %s %s %s %s\n",
                       g, f(A["SETTLE", g, "warm"]), f(A["SETTLE", g, "nsteps"]),
                       f(A["SETTLE", g, "alpha_lin"]), f(A["SETTLE", g, "amp_taper_pct"]),
                       f(A["SETTLE", g, "deficit_pct"]), f(A["SETTLE", g, "c2"]),
                       f(A["MODEL", g, "amp_taper_pct"]), rt,
                       f(A["TEM", g, "ppm"]), f(A["TEM", g, "ppm_split_delta"]),
                       f(A["WALL", g, "seconds"])
            }
        }
    ' "$RED" | tee -a "$LOG"
    say ""
    say "  baseline (recorded, not re-run): warm 2400  alpha ${REF_ALPHA} Np/m  taper ${REF_TAPER} %  deficit ${REF_DEFICIT} %  c2 ${REF_C2} 1/m^2"
    say "  THE w2400 ROW MUST REPRODUCE THAT BASELINE -- same geometry, same flags,"
    say "  same step count.  If it does not, the sweep is not comparable and no other"
    say "  row means anything."
    say ""
    say "  HOW TO READ IT"
    say "    model %      settling prediction at that row's own WARM (v = c0):"
    say "                 7.81 / 4.28 / 1.98 / 1.04 for 2400 / 4800 / 9600 / 19200."
    say "    meas/model   ~1 at every row -> the taper IS the turn-on ramp (settling)."
    say "                 stuck near 7.9 while model % falls -> a real x sink."
    say "    drift ppm    TEM-projected beta half-window split (window 68.5333:104.8 mm);"
    say "                 +4903 / -185 ppm on the baseline.  Also a settling signature"
    say "                 if it collapses with WARM."
    say "    verdict rule, fixed BEFORE the runs: it is settled-settling if the measured"
    say "    taper falls by more than 4x from WARM 2400 to 19200 AND tracks model % to"
    say "    within a factor 1.5 at every row; it is a real sink if the measured taper"
    say "    at WARM 19200 stays within 20 % of 7.876 %."
    say "  reduce file  $RED"
fi

if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $RED"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
