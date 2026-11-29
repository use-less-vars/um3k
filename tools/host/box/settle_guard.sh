#!/usr/bin/env bash
# settle_guard.sh -- is the base PEC dump SETTLED?  Move the window, watch the numbers.
#
# THE QUESTION
#   temp/box_width/dump_box_base_pec.npz (strip 12, n_pml 6, n_clean 18, ny 48, PEC
#   y walls, warm 2400 + acc 1350 = 3750 steps) is read as a line with a loss:
#   S_x falls 15.13 % and |E| 7.88 % along the 108 mm span, and ln|S_x| is very
#   nearly QUADRATIC in x (c1 +9.517719e-02 1/m, c2 -1.445341e+01 1/m^2; the flux
#   is flat at BOTH ends and steepest mid-span).  A real, uniform loss is a
#   straight line in ln|S|.  A parabola is what an UNFINISHED TURN-ON looks like,
#   because the drive is ramped in over the warm-up
#
#       ramp      = min(1.0, (n + 1) / n_warm)        emfit/studies.py
#       drive_now = drive * ramp * sin(2*pi*f0*n*dt)
#
#   and the accumulation window opens at exactly n = n_warm.  A station lagged
#   tau steps samples that ramp tau steps late, so its ramp finishes at
#   n = n_warm + tau, AFTER the window opened: every station is averaged over a
#   partly-unramped drive, short by an amount QUADRATIC in tau -- hence in x.
#
#   There is exactly one clean way to test that without touching the geometry:
#   hold the ramp (n_warm) and the transform (n_acc) and OPEN THE WINDOW LATER.
#   That is what emfit/studies.py's ``n_guard`` does, and boxstudy.py now exposes
#   it as ``--n-guard G``: the record becomes warm + guard + acc steps, the
#   accumulators open at n = warm + G, and ``n_acc`` -- with it the tone f0 that
#   ``snapped_tone`` derives from the window -- is UNCHANGED (studies.py:3352-3367).
#   Two runs differing only in G are therefore comparable by construction.
#
#       numbers do not move with G -> the taper is a real x-dependent sink and
#                                     the unguarded record was already settled
#       numbers collapse with G    -> the taper WAS the turn-on ramp, and the
#                                     unguarded alpha / c2 are not a measurement
#
#   Each row also prints the solver's own SETTLE lines (boxstudy.py: _settle),
#   which ask the same question the other way round: the phase constant refitted
#   on the first and on the second half of the SAME window must agree to
#   MS_SETTLE_TOL = 0.01 relative.  A record still filling fits perfectly well --
#   just a different line depending on where the window was opened.
#
# WHY EXACTLY THESE GUARDS: 0, 1350, 2700
#   * 0 is the control.  It is not an extra point, it is the IDENTITY test: with
#     n_guard = 0 every number must be the recorded baseline's, or the guard
#     patch moved the historical path and nothing else here means anything.
#   * 1350 = 4.000000 RF periods (f*dt*acc = 4.000000 at acc = 1350), i.e. the
#     same step count as the transform itself, and it is several times the
#     largest station lag tau = (x - x_port)/(c0*dt) of this box (the script
#     prints tau_max in its preflight, read off the recorded dump): by G = 1350
#     the ramp is complete for EVERY station before the window opens, so the
#     settling model predicts the quadratic taper to have essentially VANISHED.
#   * 2700 = 8.000000 RF periods, twice the first non-zero guard, because the
#     ramp is not the only way a record can still be filling: a slowly decaying
#     transient (a cavity mode of the PEC box, say) has a time constant this
#     script does not know, and one doubling is the cheapest way to see whether
#     the answer is still moving.
#   NO other guard is run: the question is "does the window position matter at
#   all", and three rows already answer it.  A guard between 0 and 1350 would be
#   the next thing to run if the answer comes back PARTIAL.
#
# WHY boxstudy IS CALLED DIRECTLY (and not through tools/recorded_run.py)
#   --n-guard is a real flag on tools/host/box/boxstudy.py, so the run needs no
#   python -c wrapper (settle_sweep.sh needed one only because warm/acc were
#   module globals).  recorded_run.py is still not usable: it replays a spec
#   (solves/specs/*.json) and no spec carries a guard, and this sweep must not
#   silently run a spec that says something else.  The exact command is printed
#   by --dry-run, and the run's own log lines ("nsteps = warm G + guard G + acc
#   G", "window = transformed steps ..", the SETTLE block) land in the row log.
#
# COST (measured, not guessed): 696960 cells = 440 x 48 x 33, 0.43952 s/step
#   (pec48: 1648.1934659481049 s for 3750 steps, temp/box_width/pec_sidewall.log)
#        G     0 -> 3750 steps -> 1648 s ~  27 min    dump ~63 MB
#        G  1350 -> 5100 steps -> 2242 s ~  37 min    dump ~63 MB
#        G  2700 -> 6450 steps -> 2835 s ~  47 min    dump ~63 MB
#   SERIAL TOTAL ~ 6725 s ~ 112 min ~ 1.9 h, plus a few seconds of reduction per
#   row.  Serial on purpose: the per-run resident set has never been measured on
#   this box (4.6 GiB free when pec48 ran), so three concurrent ~697k-cell jobs
#   are an unquantified OOM risk and an OOM at hour 2 wastes the sweep.
#
# RESTARTABLE: a row whose dump is already on disk (and non-empty) is not re-run,
#   it is only re-reduced -- so an interrupted sweep resumes where it stopped.
#   --force re-runs everything from scratch over the existing dumps.
#
# Progress: each solve's stdout goes to temp/box_width/settle_guard_g<G>.log, and
#   this script renders the solver's OWN line
#       step 1275/3750  34.00%  elapsed 640.1 s  eta 1250 s
#   as a bar -- rewritten in place on a terminal, printed once a minute under
#   nohup.  Before that line exists the bar is driven by wall time against the
#   projection and labelled ESTIMATE; a stalled log gets a [heartbeat] line.
#   Watch the raw log in a second shell with
#       tail -f temp/box_width/settle_guard_g1350.log
#
# Usage:  bash tools/host/box/settle_guard.sh [--plan | --dry-run] [--force]
#   --plan      print the rows, their projections and the pre-declared verdict
#               rule; run nothing, write nothing
#   --dry-run   --plan PLUS the exact command line of every row (and whether the
#               row would be skipped or adopted); run nothing, write nothing
#   --force     re-run even if a dump is already on disk (overwrites it)
# Env:    GUARD_OUT    output dir, default temp/box_width
#         GUARD_LIST   space-separated guard list, default "0 1350 2700"
#
# Files (all under temp/box_width unless stated):
#   settle_guard.log            this script's narrative
#   settle_guard_reduce.txt     SETTLE/MODEL/TEM blocks per dump + one GUARD line
#   settle_guard_g<G>.log       full child stdout/stderr of that row
#   dump_box_base_pec_g<G>.npz  the dumps (the recorded control is NEVER written)
#
# A row that exits non-zero ABORTS the sweep: a bad flag, a missing kernel and an
# OOM are systematic, not row-specific.  Fix the cause and re-run the same
# command -- finished rows are skipped, the failed one is retried.

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"       # tools/host/box
ROOT="$(cd "$HERE/../../.." && pwd)"                       # repository root
OUT="${GUARD_OUT:-temp/box_width}"
LOG="$ROOT/$OUT/settle_guard.log"
RED="$ROOT/$OUT/settle_guard_reduce.txt"
GUARDS="${GUARD_LIST:-0 1350 2700}"

usage() {
    printf '%s\n' \
        "usage: bash tools/host/box/settle_guard.sh [--plan | --dry-run] [--force]" \
        "  --plan      print the rows, projections and the verdict rule; run nothing" \
        "  --dry-run   --plan plus the exact command of every row; run nothing" \
        "  --force     re-run even if a dump is already on disk (overwrites it)" \
        "  GUARD_OUT   output dir, default temp/box_width" \
        "  GUARD_LIST  guard list, default \"0 1350 2700\""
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
WARM="${GUARD_WARM:-2400}"    # held: the ramp length (studies.py's n_warm)
ACC="${GUARD_ACC:-1350}"     # held: 4.000000 RF periods, on the DFT bin
W=12                        # strip cells, held
PML=6                       # x-face PML cells, held
NC=18                       # clearance cells, held
PEC="--pec-walls"           # lateral BC, held (this is the box under test)
SPEC_PER_STEP=0.43952       # s/step at 696960 cells (pec48, measured)
SETTLE_TOL=0.01             # emfit.studies.MS_SETTLE_TOL, quoted for the verdict
BASE_DUMP="$OUT/dump_box_base_pec.npz"   # the recorded warm-2400 + acc-1350 control
REF_ALPHA=0.802272          # Np/m, pairing (i), that recorded control
REF_TAPER=7.876277          # % amplitude over the span, same dump
REF_DEFICIT=15.132197       # % flux over the span, same dump
REF_C2=-14.453412           # 1/m^2, ln|S| quadratic, same dump
POLL=2                      # seconds between log polls
PROGRESS_EVERY=60           # seconds between progress prints when not a terminal

if [ "$PLAN" -eq 1 ]; then
    LOG=/dev/null           # plan/dry mode writes NOTHING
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

mkdir -p "$ROOT/$OUT"
cd "$ROOT" || exit 2            # every path below is relative to the root

say() { printf '%s\n' "$*" | tee -a "$LOG"; }
hms() { awk -v s="$1" 'BEGIN { printf "%d min %02d s", int(s / 60), s % 60 }'; }
secs_of() { awk -v n="$1" -v r="$2" 'BEGIN { printf "%d", n * r + 0.5 }'; }

NRUN=0
for _g in $GUARDS; do NRUN=$((NRUN + 1)); done

say "================================================================"
say " SETTLING GUARD sweep: does moving the window move the numbers?   $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say " mode    $([ "$PLAN" -eq 1 ] && { [ "$DRY" -eq 1 ] && echo 'DRY RUN -- nothing is executed' || echo 'PLAN ONLY -- nothing is executed'; } || echo 'RUN')"
say " root    $ROOT"
say " pythonpath  ${PP_ADDED:-not touched (already on PYTHONPATH, or no .venv/build/cpp to add)}"
say " out     $OUT"
say " log     $LOG"
say " reduce  $RED"
say " rows    GUARD = $GUARDS   (warm $WARM and acc $ACC held)"
say " held    strip $W, n_pml $PML, n_clean $NC, $PEC -> ny 48, 696960 cells, nz 33, nx 440"
say "         so every row is the recorded control's box; only the RECORD grows"
say " nsteps  warm + guard + acc:  $(for g in $GUARDS; do printf 'G%s=%d ' "$g" $((WARM + g + ACC)); done)"
say " window  opens at n = warm + guard:  $(for g in $GUARDS; do printf 'G%s=%d..%d ' "$g" $((WARM + g)) $((WARM + g + ACC - 1)); done)"
say " f0      unchanged by construction: n_acc stays $ACC, so snapped_tone"
say "         (studies.py:3352-3367) snaps the SAME tone in every row"
say " ramp    emfit/studies.py: ramp = min(1, (n+1)/n_warm), window opens at n_warm"
say " control warm $WARM (recorded, reduced here, NOT re-run):"
say "         alpha ${REF_ALPHA} Np/m, taper ${REF_TAPER} %, deficit ${REF_DEFICIT} %, c2 ${REF_C2} 1/m^2"

# --- the verdict rule, fixed HERE and printed BEFORE the first run ------------
say ""
say " VERDICT RULE (fixed before the runs; nothing below may be re-worded later)"
say "   0. VALIDITY.  Every row must print 'SETTLE window: transformed steps' and"
say "      one 'SETTLE verdict:' line.  A row without them is not read at all."
say "   1. IDENTITY.  Row G0 (guard 0, a fresh full run) must reproduce the"
say "      recorded control G0R to |dalpha| <= 1e-6 Np/m and |dtaper| <= 1e-4 pp."
say "      If it does not, the guard patch moved the historical path and the study"
say "      is VOID -- unless the recorded dump predates a change in boxstudy/"
say "      studies/trackA, in which case G0 (not G0R) is the anchor and the study"
say "      is still read, row against row.  The script prints which case it sees."
say "   2. RAMP ARTEFACT if BOTH non-zero guards collapse the taper:"
say "      taper_G1350 / taper_G0 <= 0.20 AND taper_G2700 / taper_G0 <= 0.20,"
say "      with |c2| shrinking by at least 5x.  Then the unguarded alpha_lin and"
say "      c2 are the ramp's footprint, NOT a line loss, and are not quotable."
say "   3. REAL SINK if the taper is FLAT in the guard: every row's taper within"
say "      10 % of G0's, at G1350 AND at G2700.  Then the window position is not"
say "      what produced the taper and the 15.13 % / c2 reading stands."
say "   4. PARTIAL (slow tail) otherwise: the ramp is not the whole story, a"
say "      transient slower than the guard is still filling the box, and the guard"
say "      must be grown (double GUARD_LIST) until the SETTLE beta half-split"
say "      passes in every row before any decay is quoted."
say "   5. INDEPENDENT CHECK, applied to whatever branch 2-4 returns: a row whose"
say "      SETTLE beta half-split drift EXCEEDS MS_SETTLE_TOL = $SETTLE_TOL is an"
say "      unsettled record; its numbers may be printed but not quoted.  G0 is"
say "      EXPECTED to be unsettled -- that is the hypothesis.  If G0 comes back"
say "      SETTLED, the guard has nothing to fix at this geometry: stop after G0"
say "      and re-open the question instead of spending another hour."

# --- preflight: fail fast, BEFORE the first 27-minute run --------------------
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

# The two things that actually break a boxstudy run here: the package must
# import (emfit.evolve is what studies' step loop pulls in) and the compiled
# kernel must resolve to a real file, not to a stale/absent build.
PYCHK="$(python3 - <<'PY' 2>&1
import importlib, os, sys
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
_missing=""
for f in tools/host/box/boxstudy.py tools/host/box/settle_reduce.py; do
    [ -f "$ROOT/$f" ] || _missing="$_missing $f"
done
MEM="$(awk '/^MemAvailable:/ {printf "%.1f GiB free mem", $2/1048576}' /proc/meminfo 2>/dev/null)"
DISK="$(df -Pk "$ROOT/$OUT" 2>/dev/null | awk 'NR==2 {printf "%.1f GiB free disk", $4/1048576}')"
BBYTES="?"
[ -s "$ROOT/$BASE_DUMP" ] && BBYTES=$(wc -c <"$ROOT/$BASE_DUMP")

# tau_max: the lag of the far station behind the port, in steps -- what a guard
# has to exceed before the ramp is over everywhere when the window opens.  Read
# off the recorded dump's own geometry; "-" when there is no dump to read.
TAU="$(python3 - <<'PY' 2>&1
import numpy as np
try:
    d = np.load("temp/box_width/dump_box_base_pec.npz", allow_pickle=True)
    x = np.asarray(d["plane_station_x"], dtype=float).ravel()
    p = float(np.asarray(d["x_port"]).ravel()[0])
    dt = float(np.asarray(d["plane_dt"]).ravel()[0])
    print("%.1f" % (max(abs(x[-1] - p), abs(x[0] - p)) / (299792458.0 * dt)))
except Exception:
    print("-")
PY
)"

if [ -n "$_missing" ]; then
    say ""
    say "  preflight   FATAL: missing under $ROOT:$_missing  -- nothing was run."
    say " STATUS  FAILED (rc 2)"
    say "================================================================"
    exit 2
fi
say ""
say "  preflight   python3 ${FPY:-?}   ${PYCHK:-<check produced no output>}"
say "  machine     nproc $(nproc 2>/dev/null || echo '?')${MEM:+   $MEM}${DISK:+   $DISK}"
say "  control     $BASE_DUMP $(if [ "$BBYTES" = "?" ]; then echo '(ABSENT -- row G0R will be skipped)'; else echo "($BBYTES bytes)"; fi)"
say "  tau_max     ${TAU} steps (far station's lag behind the port); a guard above it"
say "              opens the window after the ramp is over EVERYWHERE"
say "  rate        $SPEC_PER_STEP s/step, measured on this exact box"
say "================================================================"

# --- plan / dry-run: everything the run WOULD do, and nothing else -----------
if [ "$PLAN" -eq 1 ]; then
    say ""
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] nothing was executed.  The rows:"
    if [ -s "$ROOT/$BASE_DUMP" ]; then
        say ""
        say "  --- G0R  recorded control (no run, reduce only) ---"
        printf '      python3 %q --warm %s --acc %s --tag g0r --ny 48 %q\n' \
            "$ROOT/tools/host/box/settle_reduce.py" "$WARM" "$ACC" \
            "$ROOT/$BASE_DUMP"
    else
        say ""
        say "  --- G0R  SKIPPED: $BASE_DUMP is absent, so there is no recorded anchor ---"
    fi
    TOT=0
    for G in $GUARDS; do
        NSTEP=$(( WARM + G + ACC ))
        NOMINAL=$(secs_of "$NSTEP" "$SPEC_PER_STEP")
        TOT=$(( TOT + NOMINAL ))
        DUMP="$OUT/dump_box_base_pec_g${G}.npz"
        say ""
        say "  --- G$G  guard $G  nsteps $NSTEP  window $(( WARM + G ))..$(( WARM + G + ACC - 1 ))  nominal ${NOMINAL} s ($(hms "$NOMINAL")) ---"
        if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ]; then
            say "      dump on disk ($(wc -c <"$ROOT/$DUMP") bytes): the solve WOULD be skipped, reduced only"
        fi
        if [ "$DRY" -eq 1 ]; then
            printf '      python3 %q --variant base --strip-cells %s --n-pml %s --n-clean %s %s --n-guard %s --npz-out %q >>%q 2>&1\n' \
                "$ROOT/tools/host/box/boxstudy.py" "$W" "$PML" "$NC" "$PEC" "$G" \
                "$ROOT/$DUMP" "$ROOT/$OUT/settle_guard_g${G}.log"
        fi
        printf '      python3 %q --warm %s --acc %s --tag g%s --ny 48 %q\n' \
            "$ROOT/tools/host/box/settle_reduce.py" "$WARM" "$ACC" "$G" "$ROOT/$DUMP"
    done
    say ""
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] all $NRUN rows are the SAME box: strip $W, n_pml $PML,"
    say "          n_clean $NC, $PEC, warm $WARM, acc $ACC.  Only --n-guard moves, and it only"
    say "          moves WHEN the accumulators open.  f0 is the same in every row."
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] serial total ~ $TOT s ~ $(hms "$TOT") at ${SPEC_PER_STEP} s/step"
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] NOTE: settle_reduce.py's MODEL block models the UNGUARDED"
    say "          turn-on (it assumes the ramp ends where the window opens), so it is"
    say "          only meaningful on the G0 row; the table below ignores it for"
    say "          guarded rows and the GUARD line carries each row's real nsteps."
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
        printf '\r  %-6s [%s] %3d%%  %-12s elapsed %6s s  eta %6s s %s   ' \
            "$tag" "$(bar "$pctnum" 20)" "$pctnum" "$line" "$el" "$et" "$est"
    else
        if [ $(( now - LASTSHOW )) -ge "$PROGRESS_EVERY" ] || [ "$LASTSHOW" -eq 0 ]; then
            printf '  %-6s [%s] %3d%%  %-12s elapsed %6s s  eta %6s s %s\n' \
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

# --- row G0R: the recorded control, reduced here (no run) --------------------
# This is the anchor the identity check is stated against, and it costs seconds.
# It is reduced FIRST so that G0's comparison has something to compare TO even
# if G0 is the row that dies.
if [ -s "$ROOT/$BASE_DUMP" ]; then
    say ""
    say "[reduce G0R] the recorded control $BASE_DUMP"
    say "             $(wc -c <"$ROOT/$BASE_DUMP") bytes, warm $WARM + acc $ACC, NOT re-run by this script"
    python3 "$ROOT/tools/host/box/settle_reduce.py" --warm "$WARM" --acc "$ACC" \
        --tag g0r --ny 48 "$ROOT/$BASE_DUMP" 2>&1 | tee -a "$RED"
    if [ "${PIPESTATUS[0]}" -ne 0 ]; then
        say "[warn] G0R: settle_reduce.py failed on the recorded dump -- the identity"
        say "       check will have no anchor; the guard comparison itself still stands"
    fi
else
    say ""
    say "[warn] G0R: $BASE_DUMP is absent, so there is no recorded anchor to compare"
    say "       G0 against.  The rows are still comparable TO EACH OTHER."
fi

i=0
for G in $GUARDS; do
    i=$(( i + 1 ))
    TAG="g${G}"
    DUMP="$OUT/dump_box_base_pec_g${G}.npz"
    RUNLOG="$ROOT/$OUT/settle_guard_${TAG}.log"
    NSTEP=$(( WARM + G + ACC ))
    NOMINAL=$(secs_of "$NSTEP" "$SPEC_PER_STEP")
    BUDGET="$(awk -v n="$NOMINAL" 'BEGIN{printf "%d", 1.35*n}')"
    ELAPSED=""

    say ""
    say "----------------------------------------------------------------"
    say "[row $i/$NRUN] $TAG  guard $G  warm $WARM + guard $G + acc $ACC = $NSTEP steps"
    say "             window   n = $(( WARM + G ))..$(( WARM + G + ACC - 1 ))  (f0 unchanged: n_acc stays $ACC)"
    say "             nominal  ${NOMINAL} s ($(hms "$NOMINAL"))   budget ${BUDGET} s"
    say "             dump     $DUMP"

    if [ -s "$ROOT/$DUMP" ] && [ "$FORCE" -eq 0 ]; then
        say "[skip $i/$NRUN] $TAG: dump already present ($(wc -c <"$ROOT/$DUMP") bytes) -- reducing it only (--force re-runs)"
    else
        [ -s "$ROOT/$DUMP" ] && say "[force] $TAG: existing dump ($(wc -c <"$ROOT/$DUMP") bytes) will be overwritten"
        : >"$RUNLOG"
        LASTSHOW=0
        LASTN=""
        t0=$(date +%s)
        python3 "$ROOT/tools/host/box/boxstudy.py" --variant base \
            --strip-cells "$W" --n-pml "$PML" --n-clean "$NC" $PEC \
            --n-guard "$G" --npz-out "$ROOT/$DUMP" >>"$RUNLOG" 2>&1 &
        CHILD=$!
        say "[run $i/$NRUN] $TAG launched pid $CHILD  $(date -u '+%H:%M:%S') UTC  log $OUT/settle_guard_${TAG}.log"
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
            say "[abort] $TAG: boxstudy exited $rc after ${ELAPSED} s -- last lines of $RUNLOG:"
            tail -n 15 "$RUNLOG" 2>/dev/null | sed 's/^/        /'
            say "[abort] sweep stopped; fix the cause and re-run the same command --"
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
        rate=$(awk -v w="$ELAPSED" -v n="$NSTEP" 'BEGIN { printf "%.5f", w / n }')
        say "[done $i/$NRUN] $TAG ${ELAPSED} s (nominal ${NOMINAL} s, ${pct}% of it, $rate s/step) dump $(wc -c <"$ROOT/$DUMP") bytes"
        if [ "$ELAPSED" -gt "$BUDGET" ]; then
            say "  NOTE        wall ${ELAPSED} s exceeds the ${BUDGET} s budget -- re-check the machine load"
        fi
    fi

    # --- the run's OWN settling lines, carried into the table ----------------
    # Read, never recomputed: these four strings are what boxstudy's _settle()
    # printed, and the table's drift/verdict columns are exactly them.  A skipped
    # row whose log is gone gets "-", which is honest rather than invented.
    _drift="-"; _setv="-"; _bud="-"
    if [ -f "$RUNLOG" ]; then
        _drift=$(grep -m1 '^SETTLE beta:' "$RUNLOG" 2>/dev/null | sed -n 's/.*|drift|\/|beta| = \([^ ]*\).*/\1/p')
        _setv=$(grep -m1 '^SETTLE verdict:' "$RUNLOG" 2>/dev/null | sed -n 's/^SETTLE verdict: \([A-Za-z]*\).*/\1/p')
        _bud=$(grep -m1 '^BUDGET ' "$RUNLOG" 2>/dev/null | sed -n 's/.* rel=\([^ ]*\).*/\1/p')
        [ -n "$_drift" ] || _drift="-"
        [ -n "$_setv" ] || _setv="-"
        [ -n "$_bud" ] || _bud="-"
        if [ "$_setv" = "-" ]; then
            say "  NOTE        $TAG: no 'SETTLE verdict:' line in $OUT/settle_guard_${TAG}.log"
            say "              (skipped row with no log, or an older boxstudy without --n-guard)."
            say "              The reduce numbers are still the dump's; the settledness is unknown."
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
    printf 'GUARD tag=%s guard=%d nsteps=%d window=%d..%d drift_rel=%s sette_verdict=%s budget_rel=%s wall_s=%s\n' \
        "$TAG" "$G" "$NSTEP" $(( WARM + G )) $(( WARM + G + ACC - 1 )) \
        "$_drift" "$_setv" "$_bud" "${ELAPSED:-skip}" >>"$RED"
done

# --- summary -----------------------------------------------------------------
t_all=$(( $(date +%s) - t_all0 ))
say ""
say "================================================================"
say " guard sweep finished  $(date -u '+%Y-%m-%dT%H:%M:%SZ')  wall ${t_all} s ($(hms "$t_all"))"

if [ -s "$RED" ]; then
    say ""
    # Twelve plain, space-separated columns, one line per row.  settle_reduce.py
    # prints only the FIRST line of each record with tag= (SETTLE2/MODEL carry
    # their numbers on a second, untagged line), so the tag is carried forward
    # here -- and that is also why the untagged second lines file under "".
    # MODEL is deliberately NOT a column: its prediction assumes the ramp ends
    # where the window opens, which is only true on the G0 rows.
    say "  tag   guard  nsteps  window_first  alpha_Np_m  taper_pct  deficit_pct  c2_1_m2  ppm  drift_rel  settle  budget_rel  wall_s"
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
                printf "%-5s %-6s %-7s %-13s %-10s %-10s %-12s %-9s %-5s %-10s %-7s %-11s %s\n",
                       g, f(A["GUARD", g, "guard"]),
                       f((A["GUARD", g, "nsteps"] != "") ? A["GUARD", g, "nsteps"] : A["SETTLE", g, "nsteps"]),
                       f(A["GUARD", g, "window"]),
                       f(A["SETTLE", g, "alpha_lin"]), f(A["SETTLE", g, "amp_taper_pct"]),
                       f(A["SETTLE", g, "deficit_pct"]), f(A["SETTLE", g, "c2"]),
                       f(A["TEM", g, "ppm"]), f(A["GUARD", g, "drift_rel"]),
                       f(A["GUARD", g, "sette_verdict"]), f(A["GUARD", g, "budget_rel"]),
                       f(A["GUARD", g, "wall_s"])
            }
        }
    ' "$RED" | tee -a "$LOG"

    say ""
    say "  window_first  the step the accumulators opened at (warm + guard); f0 does not"
    say "                move with it, n_acc stays $ACC"
    say "  taper_pct     |E| loss over the span (sqrt of the flux ratio), pairing (i)"
    say "  c2_1_m2       the quadratic coefficient of ln|S_x|: the ramp's own signature"
    say "  drift_rel     the solver's beta half-window split, |b1-b2|/|b|; tol = $SETTLE_TOL"
    say "  settle        the solver's SETTLE verdict (beta half-split; amplitude half-split"
    say "                is unavailable in this driver -- poynting is off -- and says so)"
    say "  G0R is the recorded control reduced here, NOT re-run: warm $WARM + acc $ACC"
    say "      alpha ${REF_ALPHA} Np/m  taper ${REF_TAPER} %  deficit ${REF_DEFICIT} %  c2 ${REF_C2} 1/m^2"

    # --- the verdict, applied to the numbers that just landed -----------------
    say ""
    awk '
        function g(t, k)  { return (A["SETTLE", t, k] != "") ? A["SETTLE", t, k] : "" }
        function gd(t, k) { return (A["GUARD", t, k]  != "") ? A["GUARD", t, k]  : "" }
        {
            tgb = cur
            for (i = 1; i <= NF; i++) {
                k = $i; sub(/=.*/, "", k)
                v = $i; sub(/^[^=]*=/, "", v)
                if (k == "tag") { tgb = v; cur = v }
                A[$1, tgb, k] = v
            }
            if ($1 == "GUARD" && tgb != "g0r" && !(tgb in seen)) {
                seen[tgb] = 1; ord[++nguard] = tgb
            }
        }
        END {
            t0r = g("g0r", "amp_taper_pct"); a0r = g("g0r", "alpha_lin")
            ref = (nguard >= 1) ? ord[1] : "g0"
            t0 = g(ref, "amp_taper_pct"); a0 = g(ref, "alpha_lin")
            c0 = g(ref, "c2")

            printf "  [identity] "
            if (t0 == "" || t0 == "-") {
                printf "the reference row (%s) has no taper: no fresh control, so no\n", ref
                printf "             identity check and no readable comparison.  Re-run that row.\n"
            } else if (t0r == "" || t0r == "-") {
                printf "no recorded control (G0R) to compare against; %s (%s %% taper) IS\n", ref, t0
                printf "             the anchor, so every row is read against %s.\n", ref
            } else {
                da = (a0 != "") ? (a0 - a0r) : 0
                dt = t0 - t0r
                printf "%s alpha %+.6f Np/m / taper %+.6f pp vs the recorded control\n", ref, da, dt
                printf "             -> %s\n", \
                       ((da <= 1e-6 && da >= -1e-6 && dt <= 1e-4 && dt >= -1e-4) ? \
                        "IDENTICAL: the guard patch does not move the G=0 path" : \
                        "MISMATCH: either the patch moved the historical path (STUDY VOID) or the recorded dump predates a change -- the reference row is then the anchor, not G0R")
            }

            vd = ""
            if (nguard < 2 || t0 == "" || t0 == "-" || t0 + 0.0 == 0.0) {
                vd = "no rule fired (INCOMPLETE)"
                printf "  [verdict]  INCOMPLETE: %d guarded row(s) reduced, and rules 2-4 need\n", nguard
                printf "             the reference row plus at least one non-zero guard.  Read the\n"
                printf "             rows, not this line.\n"
            } else {
                flat = 1; coll = 1; quench = 1; nr = 0; ratios = ""
                for (i = 2; i <= nguard; i++) {
                    ti = g(ord[i], "amp_taper_pct"); ci = g(ord[i], "c2")
                    if (ti == "" || ti == "-") { flat = 0; coll = 0; quench = 0; continue }
                    r = ti / t0
                    nr++
                    ratios = ratios sprintf("%s/%s %.4f  ", ord[i], ref, r)
                    if (!(r <= 1.10 && r >= 0.90)) flat = 0
                    if (!(r <= 0.20)) coll = 0
                    if (ci == "" || ci == "-" || c0 + 0.0 == 0.0) quench = 0
                    else if ((ci + 0.0) * (ci + 0.0) > 0.04 * (c0 + 0.0) * (c0 + 0.0)) quench = 0
                }
                printf "  [verdict]  taper ratios %s c2 %s %s\n", ratios, ref, c0
                if (nr == 0) {
                    vd = "no rule fired (INCOMPLETE)"
                    printf "             INCOMPLETE: no non-zero guard row carries a taper value.\n"
                } else if (coll && quench) {
                    vd = "RAMP ARTEFACT (rule 2)"
                    printf "             RAMP ARTEFACT (rule 2): the taper collapses and |c2| falls >=5x once the window opens after the ramp.  The unguarded alpha_lin and c2 are the turn-on, NOT a line loss, and are not quotable.\n"
                } else if (flat) {
                    vd = "REAL SINK (rule 3)"
                    printf "             REAL SINK (rule 3): the taper is flat in the guard, so the window position did not produce it and the 15.13 %% / c2 reading stands.\n"
                } else {
                    vd = "PARTIAL / SLOW TAIL (rule 4)"
                    printf "             PARTIAL / SLOW TAIL (rule 4): neither flat nor collapsed.  Something slower than the guard is still filling the box: double GUARD_LIST and re-run until every row settles before quoting any decay.\n"
                }
            }

            # The footer below reads ONE column of ONE row (the sette_verdict of
            # ref) plus the rule name the [verdict] block above settled on (vd).
            # It therefore never speaks for rows it did not inspect, and never
            # recommends a stop against a non-identity verdict: a PASS beta
            # half-split does not clear a record the verdict block called the
            # turn-on (rule 2).
            printf "  [settled]  "
            anyun = 0; nset = 0; nunk = 0; unk = ""
            for (i = 1; i <= nguard; i++) {
                dr = gd(ord[i], "drift_rel")
                if (dr == "" || dr == "-") {
                    printf "%s=unknown ", ord[i]
                    nunk++; unk = unk " " ord[i]
                    continue
                }
                bad = (dr + 0.0 > 0.01)
                if (bad) anyun = 1; else nset++
                printf "%s=%s(%s) ", ord[i], (bad ? "UNSETTLED" : "settled"), dr
            }
            printf "\n"
            v0 = gd(ref, "sette_verdict")
            if (v0 == "PASS" && vd == "no rule fired (INCOMPLETE)")
                printf "             Scoped to %s -- the only row whose SETTLE verdict this line\n             reads: it is SETTLED and the verdict block above fired no rule, so\n             nothing here argues for spending the doubling.  Any row marked\n             unknown/UNSETTLED above is NOT covered by that.\n", ref
            else if (v0 == "PASS")
                printf "             the reference row %s came back SETTLED, but on its own that\n             settles nothing: the verdict block above fired %s.  No stop\n             recommendation from this line -- read the [verdict] line, not this one.\n", ref, vd
            else if (anyun)
                printf "             At least one row is above MS_SETTLE_TOL and may not be quoted\n             as a measurement of the line (rule 5).\n"
            else
                printf "             The %d row(s) carrying a settle verdict are inside MS_SETTLE_TOL\n             (rule 5); %s itself is '%s'.\n", nset, ref, (v0 == "" ? "no verdict" : v0)
            if (nunk)
                printf "             %d row(s) carry no drift and were NOT inspected:%s\n", nunk, unk
        }
    ' "$RED" | tee -a "$LOG"

    say ""
    say "  reduce file  $RED"
    say "  row logs     $OUT/settle_guard_g<GUARD>.log"
fi

if [ "$fail" -eq 0 ]; then
    say " STATUS  ok -- read $RED"
else
    say " STATUS  FAILED (rc $fail) -- see $LOG"
fi
say "================================================================"
exit "$fail"
