#!/usr/bin/env bash
# =============================================================================
# prod_guarded.sh -- THE PRODUCTION 119-GRID RUN, WITH THE 1350-STEP GUARD.
#
# One fixed protocol, no sweep:
#
#     warm 2400   guard 1350   acc 1350   nsteps 5100
#     accumulation window n = 3750 .. 5099   (n_open = n_warm + n_guard)
#
# Why this file exists at all: tools/host/box/trackA_energy.py already calls
# emfit.studies.microstrip_wave with `n_guard` as a keyword, but its argparse
# has no --n-guard flag, so the guard CANNOT be reached from the command line.
# Passing it therefore needs exactly one of two things: an edit to
# trackA_energy.py, or a caller.  A caller is used here, so that the tracked
# driver stays byte-identical and this launcher is the only new file.
#
# What the caller does (see PROD_GUARDED_LAUNCHER.md for the full argument):
#   1. wraps emfit.evolve.FITStepper.step, because microstrip_wave prints
#      NOTHING during a solve and has no progress hook -- the same wrapper the
#      repo already uses in .scratch/host/m3a-proof/warm_override_proof.py;
#   2. calls TA.run(..., n_guard=1350, dump_planes=True) so the run writes the
#      29-key production dump (27 tracked _dump_bins keys + plane_Ex/plane_Hx,
#      which only trackA_energy's install_dump_hook writes);
#   3. re-prints the lines trackA_energy.main() prints, then ASSERTS the things
#      a banner would have asserted if there were one:
#        b.n == 5100            the guard is IN the step count -- the dump's own
#                               plane_n_samples is 1350 either way (it pins the
#                               window LENGTH, never the origin; GUARD_APPLICABILITY
#                               section 4), so the step count is the only proof;
#        geometry == _n_grid(18) (119, 60, 33) -- the production mesh, not a
#                               boxstudy mesh; the returned wave is the authority;
#        plane_f == F0 to 1e-9   a dump at another tone mis-scales every beta;
#        bytes within 1% of _dump_bytes(18)   the smoke contract;
#        plane_station_cells 18..112, 95 stations, plane_n_samples 1350;
#        plane_Ex + plane_Hx present   the two keys that make it the shipped
#                               29-key record rather than the tracked 27;
#        residual finite and <= RUN_TOL.
#   4. reduces the dump with THE study's own reducer, tools/host/box/
#      settle_reduce.py, at the SAME flags and the SAME window as the recorded
#      unguarded production dump (which is reduced too, free, if it is on disk),
#      so the guard effect is a difference of two ppm from one reducer.
#
# NOT settle_reduce.py's MODEL block: it models the UNGUARDED turn-on (it
# assumes the ramp ends where the window opens, studies.py:3838), so it is
# meaningless for guard > 0.  The MODEL line is echoed for the record and is
# called out as inapplicable; the GUARD line below carries this run's nsteps.
#
# NOT box_width_verdict.py: its shape gate pins the dump's station span to
# STATION_CELLS = (18, 423), the 440-cell boxstudy mesh, and refuses anything
# else -- it would refuse the 95-station production dump outright.
#
# usage
#   bash tools/host/box/prod_guarded.sh --plan        # what WOULD run; writes NOTHING
#   bash tools/host/box/prod_guarded.sh --dry-run     # same, plus the preflight
#   bash tools/host/box/prod_guarded.sh               # solve + reduce (~7 min)
#   bash tools/host/box/prod_guarded.sh --force       # re-solve even if the dump exists
#
#   PROD_OUT=temp/box_width/prod_guarded   output directory
#   PROD_REF_DUMP=...                      the recorded unguarded production dump
#   PROD_XWINDOW=0.0048:0.029866666666666667   reducer window, METRES, inclusive
#
# exit codes
#   0  solve passed every assertion AND the reducer printed a TEM line for it
#   1  the solve ran but failed an assertion (or the reducer refused the dump)
#   2  the solve itself could not start / died (preflight, import, solver error)
#   130 interrupted (SIGINT/SIGTERM: the child is killed, nothing is half-written)
# =============================================================================
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"

# --- the protocol: fixed, not flags ----------------------------------------
WARM=2400
GUARD=1350
ACC=1350
NSTEPS=$(( WARM + GUARD + ACC ))            # 5100
WIN_LO=$(( WARM + GUARD ))                  # 3750
WIN_HI=$(( WARM + GUARD + ACC - 1 ))        # 5099
TAG="prod_guarded"

# production geometry, quoted from trackA_energy.py (never re-derived here)
CELLS=$(( 119 * 60 * 33 ))                  # 235620 cells, the 119-grid
SPEC_PER_CELL_STEP=3.5721e-07               # s per cell per step, measured on host
SPEC_PER_STEP="$(awk -v a="$SPEC_PER_CELL_STEP" -v c="$CELLS" 'BEGIN{printf "%.6f", a*c}')"

OUT="${PROD_OUT:-temp/box_width/prod_guarded}"
DUMP="$ROOT/$OUT/dump_${TAG}.npz"
RUNLOG="$ROOT/$OUT/${TAG}_run.log"
LOG="$ROOT/$OUT/${TAG}.log"
REDUCE="$ROOT/$OUT/${TAG}_reduce.txt"
REF_DUMP="${PROD_REF_DUMP:-$ROOT/temp/sheet-large/host_runs/dump_A_lumped_w2400_a1350.npz}"
XWINDOW="${PROD_XWINDOW:-0.0048:0.029866666666666667}"   # the whole 95-station span

PLAN=0
DRY=0
FORCE=0
for arg in "$@"; do
    case "$arg" in
        --plan)     PLAN=1 ;;
        --dry-run)  PLAN=1; DRY=1 ;;
        --force)    FORCE=1 ;;
        -h|--help)  sed -n '2,70p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) printf 'prod_guarded.sh: unknown argument %s (try --plan, --force, -h)\n' "$arg" >&2
           exit 2 ;;
    esac
done

# PLAN writes NOTHING: no directory, no log, no dump.
if [ "$PLAN" -eq 1 ]; then
    LOG=/dev/null
else
    mkdir -p "$(dirname "$LOG")" || exit 2
    : >"$LOG"
fi

say() { printf '%s\n' "$*" | tee -a "$LOG"; }
hms() { local s=$1; printf '%d:%02d:%02d' $(( s / 3600 )) $(( (s % 3600) / 60 )) $(( s % 60 )); }
secs_of() { awk -v n="$1" -v r="$2" 'BEGIN{printf "%d", n*r + 0.5}'; }

CPID=""
on_signal() {
    say ""
    say "[signal] interrupted -- killing the child"
    if [ -n "$CPID" ] && kill -0 "$CPID" 2>/dev/null; then
        kill -TERM "$CPID" 2>/dev/null
        sleep 1
        kill -KILL "$CPID" 2>/dev/null
    fi
    say "[signal] nothing half-written was kept: $DUMP is written by the child alone"
    exit 130
}
trap on_signal INT TERM

# --- python path: the caller imports trackA_energy + emfit ----------------
export PYTHONPATH="$ROOT:$ROOT/tools/host/box"
for extra in "$ROOT/.venv/lib/python3.12/site-packages" "$ROOT/build/cpp"; do
    [ -d "$extra" ] && export PYTHONPATH="$PYTHONPATH:$extra"
done

PYBIN="${PROD_PYTHON:-python3}"
PYCHK="$("$PYBIN" -c 'import sys,numpy;print(sys.version.split()[0], "numpy", numpy.__version__)' 2>&1)"
RC_CHK=$?
RAM=""
command -v free >/dev/null 2>&1 && RAM="mem $(free -g 2>/dev/null | awk '/^Mem:/{print $2"G total, "$7"G avail"}')"
DUMP_SIZE="?"
[ -s "$DUMP" ] && DUMP_SIZE="$(wc -c <"$DUMP" | tr -d ' ')"

NOMINAL=$(secs_of "$NSTEPS" "$SPEC_PER_STEP")
BUDGET_S=$(awk -v n="$NOMINAL" 'BEGIN{printf "%d", 1.35*n}')

# =============================================================================
say "================================================================"
say "PROD GUARDED -- production 119-grid run WITH the 1350-step guard"
say "================================================================"
say "  solver      emfit.studies.microstrip_wave, via trackA_energy.run()"
say "  protocol    warm $WARM  guard $GUARD  acc $ACC  nsteps $NSTEPS"
say "  window      accumulation opens at n = $WIN_LO (n_warm + n_guard), samples $WIN_LO..$WIN_HI"
say "  guard in T0 $GUARD steps = 4.000000 RF periods (dt = 5.084199652082656e-13 s)"
say "  mesh        n_sub 6, n_clean 18, n_pml 6, n_line 112 -> $CELLS cells"
say "  reducer     tools/host/box/settle_reduce.py (--warm $WARM --acc $ACC --ny 60 --strip 24 35)"
say "              window $XWINDOW m, same flags for the recorded unguarded reference"
say "  rate        $SPEC_PER_STEP s/step -> nominal ${NOMINAL} s ($(hms "$NOMINAL")); watchdog ${BUDGET_S} s"
say "  out         $OUT"
say "  python3     ${PYCHK:-<check produced no output>}"
say "  machine     nproc $(nproc 2>/dev/null || echo '?')${RAM:+   $RAM}"
say "  dump        $DUMP ${DUMP_SIZE:+($DUMP_SIZE bytes)}"
say "  reference   $REF_DUMP $( [ -s "$REF_DUMP" ] && echo "(present -- reduced too, free)" || echo "(ABSENT -- no reference row)" )"
say "================================================================"

if [ "$PLAN" -eq 1 ]; then
    say ""
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] 1 solve  warm $WARM + guard $GUARD + acc $ACC = $NSTEPS steps"
    say "          window opens at n = $WIN_LO; nominal $(secs_of "$NSTEPS" "$SPEC_PER_STEP") s"
    if [ -s "$DUMP" ] && [ "$FORCE" -eq 0 ]; then
        say "          SKIPPED: $DUMP is present and non-empty (use --force to re-solve)"
    else
        say "          would write $DUMP and $RUNLOG"
    fi
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] 2 assert b.n == $NSTEPS, geometry == (119, 60, 33), plane_f == F0,"
    say "          bytes within 1% of the smoke size, station cells 18..112 / 95 stations,"
    say "          plane_n_samples == $ACC, plane_Ex + plane_Hx present, residual <= RUN_TOL"
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] 3 reduce $TAG and (if present) the recorded unguarded reference"
    say "          with settle_reduce.py at ONE window; the guard effect is TEM ppm(g0) - TEM ppm(g$GUARD)"
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] NOTE settle_reduce.py's MODEL block models the UNGUARDED turn-on"
    say "          (ramp ends where the window opens); it is echoed but NOT valid for guard > 0."
    say "[$([ "$DRY" -eq 1 ] && echo dry-run || echo plan)] plan writes NOTHING (log is /dev/null, no directory, no dump)"
    say "================================================================"
    exit 0
fi

# =============================================================================
# 1. the solve
# =============================================================================
if [ -s "$DUMP" ] && [ "$FORCE" -eq 0 ]; then
    say ""
    say "[1/3] solve SKIPPED: $DUMP is present ($DUMP_SIZE bytes).  --force re-solves."
else
    say ""
    # --- preflight: ~2 s, and it NAMES the failure -------------------------
    # Without it an import/path error inside the child is indistinguishable
    # from a slow start (the child prints nothing until the solve ends), so it
    # arrives either as a 7-minute-looking hang or as a bare rc!=0.
    PRE_OUT="$("$PYBIN" -c 'import trackA_energy, emfit.evolve' 2>&1)"
    RC_PRE=$?
    if [ "$RC_PRE" -ne 0 ]; then
        say "[FAIL] preflight: $PYBIN -c 'import trackA_energy, emfit.evolve' exited rc=$RC_PRE"
        while IFS= read -r l; do say "      $l"; done < <(printf '%s\n' "$PRE_OUT")
        say "      PYTHONPATH=$PYTHONPATH"
        exit 2
    fi
    say "[1/3] preflight ok: trackA_energy + emfit.evolve import (rc=0)"
    say "[1/3] solve: $NSTEPS steps, nominal ${NOMINAL} s ($(hms "$NOMINAL")), watchdog ${BUDGET_S} s"
    say "      progress is read from the child's own PROGRESS lines (500 steps or 30 s)"
    : >"$RUNLOG"

    # ROOT travels as an argv element, NOT as an exported environment
    # variable: the heredoc below is quoted ('PY'), so nothing inside it is
    # shell-expanded and it can only see what it is handed.  (It used to read
    # os.environ["PROD_ROOT"], which this script never exports -- KeyError in
    # the first second of a run whose --plan smoke test exits before that line.)
    "$PYBIN" - "$ROOT" "$DUMP" "$GUARD" "$WARM" "$ACC" >"$RUNLOG" 2>&1 <<'PY' &
import os, sys, threading, time

ROOT = sys.argv[1]        # argv, not environ: the heredoc sees no shell state
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "host", "box"))

import numpy as np
import trackA_energy as TA
from emfit import evolve

DUMP, GUARD, WARM, ACC = (sys.argv[2], int(sys.argv[3]),
                          int(sys.argv[4]), int(sys.argv[5]))
NSTEPS = WARM + GUARD + ACC
FITStepper = evolve.FITStepper


class SolveProgress:
    """Wrap FITStepper.step: microstrip_wave prints nothing and has no hook.

    The caller owns progress -- the pattern the repo already uses in
    .scratch/host/m3a-proof/warm_override_proof.py.  The line shape is the one
    settle_guard.sh renders as a bar.
    """

    def __init__(self, total, every_s=30.0):
        self.total = max(1, int(total))
        self.every_s = float(every_s)
        self.steps = 0
        self.t0 = None
        self._stop = threading.Event()
        self._thr = None
        self._orig = FITStepper.step

    def _counted(self, stepper, current=None):
        if self.t0 is None:
            self.t0 = time.time()
        self.steps += 1
        return self._orig(stepper, current)

    @staticmethod
    def _clock(s):
        s = int(max(0.0, round(s)))
        return "%d:%02d:%02d" % (s // 3600, (s % 3600) // 60, s % 60)

    def emit(self):
        if self.t0 is None:
            return
        el = time.time() - self.t0
        rate = (self.steps / el) if el > 0 else 0.0
        eta = ((self.total - self.steps) / rate) if rate > 0 else 0.0
        print("PROGRESS  step %d/%d  %5.1f%%  elapsed %.1f s  rate %.2f steps/s  eta %s"
              % (self.steps, self.total, 100.0 * self.steps / self.total, el, rate,
                 self._clock(eta)), flush=True)

    def _loop(self):
        last = time.time()
        while not self._stop.wait(1.0):
            if time.time() - last >= self.every_s:
                self.emit()
                last = time.time()

    def __enter__(self):
        FITStepper.step = self._counted
        if os.environ.get("PROD_PROGRESS", "1") != "0":
            self._thr = threading.Thread(target=self._loop, daemon=True)
            self._thr.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        if self._thr is not None:
            self._thr.join(timeout=2.0)
        FITStepper.step = self._orig
        self.emit()
        return False


def geo_of(wave):
    """(nx, ny, nz) off the returned wave -- the authoritative grid."""
    g = getattr(wave, "geometry", None)
    if g is None:
        raise SystemExit("PROD_FAIL: the returned wave carries no .geometry")
    try:
        t = tuple(int(v) for v in tuple(g)[:3])
        if len(t) == 3:
            return t
    except TypeError:
        pass
    return (int(g.nx), int(g.ny), int(g.nz))


def main():
    print("LAUNCH tag=prod_guarded warm=%d guard=%d acc=%d nsteps=%d window=%d..%d"
          % (WARM, GUARD, ACC, NSTEPS, WARM + GUARD, WARM + GUARD + ACC - 1), flush=True)
    print("  n_guard is passed to microstrip_wave as a KEYWORD by this caller:",
          "trackA_energy's argparse has no --n-guard flag.", flush=True)

    t0 = time.time()
    with SolveProgress(NSTEPS) as prog:
        r = TA.run(warm=WARM, acc=ACC, n_guard=GUARD, dump_planes=True,
                   npz_out=DUMP, tag="prod_guarded", f_target=TA.F_TARGET)
    wall = time.time() - t0

    b = r["budget"]
    print(b.table())
    print("  steps=%d  elapsed=%.2f s  residual=%.3e  %s"
          % (b.n, wall, b.rel_residual,
             TA._verdict(b.rel_residual, TA.RUN_TOL)), flush=True)
    if getattr(b, "split_pml", False):
        print(b.pml_table(), flush=True)
    if r.get("dump_path"):
        print("  dump: %s" % r["dump_path"], flush=True)

    bad = []
    if int(b.n) != NSTEPS:
        bad.append("budget.n=%d != nsteps=%d (the guard is not in the step count)"
                   % (int(b.n), NSTEPS))
    if not (np.isfinite(b.rel_residual) and b.rel_residual <= TA.RUN_TOL):
        bad.append("residual %.3e exceeds RUN_TOL %.1e" % (b.rel_residual, TA.RUN_TOL))

    try:
        geo = geo_of(r["wave"])
    except SystemExit as exc:
        geo = None
        bad.append(str(exc))
    want = tuple(int(v) for v in TA._n_grid(TA.N_CLEAN))
    if geo is not None and geo != want:
        bad.append("geometry %s != the production grid %s" % (str(geo), str(want)))

    keys = []
    if not os.path.exists(DUMP):
        bad.append("%s was not written" % DUMP)
    else:
        size = os.path.getsize(DUMP)
        want_b = int(TA._dump_bytes(TA.N_CLEAN))
        if abs(size - want_b) > 0.01 * want_b:
            bad.append("dump is %d B, %.2f%% off the smoke size %d B"
                       % (size, 100.0 * (size - want_b) / want_b, want_b))
        with np.load(DUMP, allow_pickle=True) as z:
            keys = list(z.files)
            pf = float(np.asarray(z["plane_f"]).ravel()[0])
            ns = int(np.asarray(z["plane_n_samples"]).ravel()[0])
            cells = np.asarray(z["plane_station_cells"]).astype(int).ravel()
            ez = tuple(int(v) for v in z["plane_Ez"].shape)
        rel = pf / TA.F0 - 1.0
        if abs(rel) > 1e-9:
            bad.append("plane_f %.12g Hz is %+.3e off F0 %.12g Hz"
                       % (pf, rel, TA.F0))
        if ns != ACC:
            bad.append("plane_n_samples=%d != acc=%d" % (ns, ACC))
        if cells.size != int(TA.N_STATIONS):
            bad.append("plane_station_cells has %d stations != %d"
                       % (cells.size, int(TA.N_STATIONS)))
        if cells.size and (cells[0] != int(TA.X_FIRST) or cells[-1] != int(TA.X_LAST)):
            bad.append("plane_station_cells %d..%d != %d..%d"
                       % (cells[0], cells[-1], int(TA.X_FIRST), int(TA.X_LAST)))
        if ez[0] != int(TA.N_STATIONS):
            bad.append("plane_Ez station axis %d != %d" % (ez[0], int(TA.N_STATIONS)))
        for extra in ("plane_Ex", "plane_Hx"):
            if extra not in keys:
                bad.append("%s is absent: this is the tracked 27-key _dump_bins"
                           " record, not the shipped 29-key one" % extra)
        print("PRODBIN tag=prod_guarded keys=%d plane_Ez=%s plane_f=%.12g samples=%d"
              " stations=%d cells=%d..%d bytes=%d"
              % (len(keys), str(ez), pf, ns, cells.size,
                 cells[0] if cells.size else -1,
                 cells[-1] if cells.size else -1,
                 os.path.getsize(DUMP)), flush=True)

    # the GUARD line settle_guard.sh's table reads: this run's REAL step count
    print("GUARD tag=prod_guarded guard=%d nsteps=%d window=%d..%d budget_rel=%.3e wall_s=%.0f"
          % (GUARD, int(b.n), WARM + GUARD, WARM + GUARD + ACC - 1,
             b.rel_residual, wall), flush=True)

    if bad:
        for msg in bad:
            print("ASSERT_FAIL %s" % msg, flush=True)
        print("SOLVE_FAIL", flush=True)
        return 1
    print("ASSERT_OK geometry=%s steps=%d guard=%d window=%d..%d keys=%d"
          % (str(geo), int(b.n), GUARD, WARM + GUARD, WARM + GUARD + ACC - 1, len(keys)),
          flush=True)
    print("SOLVE_OK", flush=True)
    return 0


raise SystemExit(main())
PY
    CPID=$!

    POLL=2
    PROGRESS_EVERY=60
    [ -t 1 ] && PROGRESS_EVERY=10
    LAST_LINE=""
    LAST_CHANGE=$(date +%s)
    T_START=$(date +%s)
    BAR=""
    while kill -0 "$CPID" 2>/dev/null; do
        sleep "$POLL"
        LINE="$(grep -a '^PROGRESS' "$RUNLOG" 2>/dev/null | tail -1)"
        NOW=$(date +%s)
        if [ -n "$LINE" ] && [ "$LINE" != "$LAST_LINE" ]; then
            LAST_LINE="$LINE"
            LAST_CHANGE=$NOW
            PCT=$(printf '%s' "$LINE" | sed -n 's/.*step [0-9]*\/[0-9]*  *\([0-9.]*\)%.*/\1/p')
            WORD=$(printf '%s' "$LINE" | sed -n 's/.*step \([0-9]*\)\/\([0-9]*\).*/\1 of \2/p')
            FILL=$(awk -v p="${PCT:-0}" 'BEGIN{n=int(p/2.5); if(n>40)n=40; s=""; for(i=0;i<40;i++) s=s (i<n?"#":"."); print s}')
            BAR="[$FILL] ${PCT:-?}%  $WORD"
            say "      $BAR"
        else
            if [ $(( NOW - LAST_CHANGE )) -ge "$PROGRESS_EVERY" ]; then
                LAST_CHANGE=$NOW
                say "      [heartbeat] $(hms $(( NOW - T_START ))) elapsed, no new solver line; log $(wc -c <"$RUNLOG" 2>/dev/null | tr -d ' ') B"
            fi
            if [ $(( NOW - T_START )) -gt "$BUDGET_S" ]; then
                say "      [watchdog] ${BUDGET_S} s exceeded -- killing the child"
                kill -TERM "$CPID" 2>/dev/null
                sleep 1
                kill -KILL "$CPID" 2>/dev/null
                break
            fi
        fi
    done
    wait "$CPID"
    RC=$?
    CPID=""
    say "      solver exited rc=$RC after $(hms $(( $(date +%s) - T_START )))"

    # the child's own report, minus the progress chatter
    while IFS= read -r l; do say "      $l"; done < <(grep -av '^PROGRESS' "$RUNLOG")

    if [ "$RC" -ne 0 ] || ! grep -aq '^SOLVE_OK' "$RUNLOG"; then
        say "[FAIL] the solve did not pass its own assertions (rc=$RC); no reduction attempted"
        exit 1
    fi
fi

# =============================================================================
# 2. reduce -- ONE reducer, ONE window, the guarded dump and (free) the
#    recorded unguarded one, so the guard effect is a difference of ppm
# =============================================================================
say ""
say "[2/3] reduce with settle_reduce.py at window $XWINDOW m (METRES, inclusive)"
XL0="${XWINDOW%%:*}"
XL1="${XWINDOW##*:}"
: >"$REDUCE"

reduce_one() {   # $1 = tag, $2 = dump path
    "$PYBIN" "$ROOT/tools/host/box/settle_reduce.py" \
        --warm "$WARM" --acc "$ACC" --tag "$1" \
        --ny 60 --nz 33 --k-strip 6 --strip 24 35 \
        --x-window "$XL0" "$XL1" "$2" 2>&1 | tee -a "$REDUCE"
    return "${PIPESTATUS[0]}"
}

say "      --- row $TAG : $DUMP"
reduce_one "$TAG" "$DUMP"
RC_RED=$?
if [ "$RC_RED" -ne 0 ]; then
    say "[FAIL] the reducer exited rc=$RC_RED on the guarded dump"
    exit 1
fi
if ! grep -aq "^TEM tag=$TAG " "$REDUCE"; then
    say "[FAIL] no TEM line for $TAG -- the reducer did not measure this dump"
    exit 1
fi
if grep -aq "^TEM tag=$TAG FAILED=" "$REDUCE"; then
    say "[FAIL] $(grep -a "^TEM tag=$TAG FAILED=" "$REDUCE")"
    exit 1
fi

PPM_G=""
PPM_G=$(grep -a "^TEM tag=$TAG ppm=" "$REDUCE" | sed -n 's/.* ppm=\([-+0-9.]*\).*/\1/p' | tail -1)

if [ -s "$REF_DUMP" ]; then
    say ""
    say "      --- row g0 : $REF_DUMP  (recorded, warm 2400 acc 1350, NO guard)"
    reduce_one "g0" "$REF_DUMP" || say "      [warn] the reference row failed; the delta is not reported"
    PPM_0=$(grep -a '^TEM tag=g0 ppm=' "$REDUCE" | sed -n 's/.* ppm=\([-+0-9.]*\).*/\1/p' | tail -1 || true)
else
    PPM_0=""
    say "      reference dump absent -- no g0 row, so no delta is claimed"
fi

# =============================================================================
# 3. the machine-readable summary
# =============================================================================
say ""
say "[3/3] summary"
say "================================================================"
if [ -n "$PPM_G" ] && [ -n "${PPM_0:-}" ]; then
    awk -v a="$PPM_0" -v b="$PPM_G" -v g="$GUARD" -v w="$WARM" -v n="$NSTEPS" 'BEGIN{
        printf "PROD_GUARD effect_ppm=%+.3f  ref_ppm=%+.3f  guard_ppm=%+.3f  guard=%d  warm=%d  nsteps=%d\n", b-a, a, b, g, w, n}'
else
    awk -v b="${PPM_G:-nan}" -v g="$GUARD" -v w="$WARM" -v n="$NSTEPS" 'BEGIN{
        printf "PROD_GUARD effect_ppm=unmeasured  guard_ppm=%s  guard=%d  warm=%d  nsteps=%d\n", b, g, w, n}'
fi
say "  guarded dump  $DUMP"
say "  reducer log   $REDUCE"
say "  full log      $LOG"
say "  reading       one reducer, one window, one mesh: ref_ppm and guard_ppm differ"
say "                ONLY in when the accumulators opened (n=$WARM vs n=$WIN_LO)."
say "                settle_reduce.py's MODEL line is the UNGUARDED model -- echo only."
say "================================================================"
exit 0
