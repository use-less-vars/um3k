#!/usr/bin/env bash
# tools/host/c9/run_c9_capture.sh -- the operator's ONE entry point for C9/V1, the
# Z0 calibration of the legacy port source.  Prereg (frozen, sha256
# a9f42aed24ec38eecd56f074b3153e9ef6b2e360a15dc775ad7aabf2f20bc7c1):
# tools/host/c9/PREREG_V1_CAPTURE.md
#
# It solves ONE arm (pml) WITH --capture-signals, so the npz carries the raw
# recorder trace (rec, unchanged) AND the 11 raw study quantities per step (cap),
# with the study's own single-bin values stored beside them.  Nothing is analysed
# here: no DFT, no impedance, no gate (PREREG s9).
#
#   WHY ONE ARM: cap is the study's own quantities read at the study's own plane;
#   the pecref control answers a different question (s7) and is NOT needed to
#   calibrate Z0.
#
#   COST: NO 3200-step pulse run has been measured on this host.  The only basis
#   is run_s1.sh's note for the SAME mesh, which disagrees with itself:
#   0.04-0.09 s/step, i.e. ~2-5 min per 3200-step solve, plus ~1 min of smoke.
#   The live meter (one line every 200 steps) is the truth; never the range.
#
#   NOT MID-SOLVE RESUMABLE (PREREG s10): emfit/studies.py:3897-3903 refuses a
#   checkpoint resume when `history is not None` -- exactly the pulse path --
#   because `history` is indexed by absolute step.  A crash or a kill costs ONE
#   FULL 3200-STEP SOLVE.  Restart is STAGE-LEVEL only, and nothing here ever
#   deletes an npz:
#     stage 1  smoke  200 steps  -> rewrites its own _smoke npz every run
#     stage 2  full  3200 steps  -> SKIPPED if present; FORCE=1 overwrites it
#
#   DRYRUN=1 prints every command and exits 0 unsolved.  FORCE=1 re-solves the
#   full stage.  --threads N / EMFIT_THREADS=N override the half-cores default;
#   solves are niced, and the thread env is exported before any interpreter.
#
#   EXIT: 0 the file meets PREREG s8's CAPTURED; 20 PARTIAL; 21 FAILED; 22 the
#   npz is missing; 12 preflight; 2 bad usage / no repo root; otherwise the
#   solve's own status (run_pulse.py returns 2 when it refuses to guess
#   j_centre rather than type it).
# =============================================================================
set -uo pipefail
_DIE() { echo "FATAL: $*" >&2; exit 2; }
_THREADS_ARG=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --threads)   [ "$#" -ge 2 ] || _DIE "--threads needs a value (e.g. --threads 4)"
                     _THREADS_ARG="$2"; shift 2 ;;
        --threads=*) _THREADS_ARG="${1#--threads=}"; shift ;;
        -h|--help)   echo "usage: $0 [--threads N]  (DRYRUN=1 plan, FORCE=1 re-solve; header above)"; exit 0 ;;
        *) _DIE "unknown argument '$1' -- this script takes --threads N only; other flags belong to run_pulse.py" ;;
    esac
done
_CORES="$(nproc 2>/dev/null || true)"
case "$_CORES" in ''|*[!0-9]*) _CORES=1 ;; esac
[ "$_CORES" -ge 1 ] || _CORES=1
_HALF=$(( (_CORES + 1) / 2 )); [ "$_HALF" -ge 1 ] || _HALF=1
_EXPLICIT=1
if   [ -n "$_THREADS_ARG" ];      then _THREADS="$_THREADS_ARG"; _FROM="--threads"
elif [ -n "${EMFIT_THREADS:-}" ]; then _THREADS="$EMFIT_THREADS"; _FROM="EMFIT_THREADS"
else _THREADS="$_HALF"; _FROM="default, half of $_CORES cores"; _EXPLICIT=0; fi
case "$_THREADS" in ''|*[!0-9]*) _DIE "thread cap '$_THREADS' (from $_FROM) is not a positive integer" ;; esac
[ "$_THREADS" -ge 1 ] || _DIE "thread cap '$_THREADS' (from $_FROM) must be >= 1"
for _V in OMP_NUM_THREADS MKL_NUM_THREADS OPENBLAS_NUM_THREADS NUMEXPR_NUM_THREADS; do
    eval "_CUR=\${$_V:-}"
    if [ "$_EXPLICIT" -eq 1 ] || [ -z "$_CUR" ]; then eval "export $_V=\"\$_THREADS\""; fi
done
unset _V _CUR
_PRIO=""
command -v ionice >/dev/null 2>&1 && _PRIO="ionice -c3"
if command -v nice >/dev/null 2>&1; then _PRIO="${_PRIO:+$_PRIO }nice -n 19"; fi
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$HERE"
while [ ! -d "$REPO/emfit" ]; do
    [ "$REPO" = "/" ] && _DIE "no repo root: walked up from $HERE to / with no emfit/ dir"
    REPO="$(dirname "$REPO")"
done
cd "$REPO" || exit 2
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
RUNDIR="$REPO/tools/host/pulse-reflection"
[ -f "$RUNDIR/run_pulse.py" ] || { echo "FAIL(preflight): $RUNDIR/run_pulse.py is missing" >&2; exit 12; }
OUT="tools/host/c9/out"
LOG="$OUT/c9_capture_$(date +%Y%m%dT%H%M%S).log"
_META="$("$PY" -c "import sys; sys.path.insert(0, r'$RUNDIR'); import run_pulse as rp; print(rp.capture_name('pml', True)); print(rp.capture_name('pml', False)); print(int(rp.SMOKE_NSTEPS)); print(int(rp.NSTEPS))")" \
  || { echo "FAIL(preflight): cannot ask run_pulse.py for its own capture names / frozen step counts" >&2; exit 12; }
CAP_SMOKE="$OUT/$(printf '%s\n' "$_META" | sed -n 1p)"
CAP_FULL="$OUT/$(printf '%s\n' "$_META" | sed -n 2p)"
WANT_SMOKE="$(printf '%s\n' "$_META" | sed -n 3p)"
WANT_FULL="$(printf '%s\n' "$_META" | sed -n 4p)"
_RUN() {   # label, args: tee keeps the run LIVE on screen *and* in $LOG
    local LABEL="$1"; shift
    if [ "${DRYRUN:-0}" = "1" ]; then
        echo "  [$LABEL] ${_PRIO:+$_PRIO }$PY -u $RUNDIR/run_pulse.py $*"; return 0
    fi
    $_PRIO "$PY" -u "$RUNDIR/run_pulse.py" "$@" 2>&1 | tee -a "$LOG"
    return "${PIPESTATUS[0]}"
}
_CHECK() { # npz, expected rows, label, mode(smoke|full) -- PREREG s8, no impedance
    local NPZ="$1" WANT="$2" LABEL="$3" MODE="$4"
    if [ ! -f "$NPZ" ]; then
        echo "### $LABEL: $NPZ does not exist -- the solve wrote nothing." >&2
        return 22
    fi
    "$PY" - "$NPZ" "$WANT" "$LABEL" "$MODE" <<'PY'
import os
import sys

import numpy as np

path, want, label, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
C9 = ["cap", "cap_names", "n_open", "n_stations", "station_cells", "ix_port",
      "j_centre", "k_strip", "y_half", "band_lo", "band_hi", "n_bins",
      "capture_geometry_agree", "study_f0", "study_beta", "study_eps_eff",
      "study_v_stations", "study_i_stations", "study_v_port",
      "study_i_ground_truncated", "study_z0", "study_station_fit_z0",
      "study_station_fit_sigma", "study_station_fit_formed"]
BASE = ["rec", "cells", "dt", "f_pulse", "arm", "walls", "nsteps", "n_pml",
        "n_strip", "nx", "ny", "nz"]
NAMES = ["V_stn_18", "V_stn_60", "V_stn_120", "V_stn_200", "V_port",
         "I_gnd_full", "I_gnd_trunc", "I_stn_18", "I_stn_60", "I_stn_120",
         "I_stn_200"]
FIT = ["study_station_fit_z0", "study_station_fit_sigma"]

z = np.load(path, allow_pickle=False)
have = set(z.files)
print("CHECK  %s  %s" % (label, path))
print("       %d bytes, %d arrays" % (os.path.getsize(path), len(have)))
missing = [k for k in C9 + BASE if k not in have]
extra = sorted(have - set(C9) - set(BASE))
if missing:
    print("       MISSING KEYS %r" % (missing,))
if extra:
    print("       UNEXPECTED KEYS %r (PREREG s6: no extras)" % (extra,))
if missing:
    print("VERDICT %s FAILED  the npz does not carry the C9 key set" % label)
    z.close()
    raise SystemExit(21)


def num(v, fmt="%.6e"):
    """One value for a human: a complex phasor is shown as re+imj, never
    with its imaginary part silently dropped."""
    c = np.asarray(v)
    if c.size != 1:
        c = c.ravel()[0]
    c = c[()]
    if np.iscomplexobj(c):
        re, im = float(np.real(c)), float(np.imag(c))
        if not (np.isfinite(re) and np.isfinite(im)):
            return "NaN"
        return "(%s%+.6ej)" % (fmt % re, im)
    x = float(c)
    return "NaN" if not np.isfinite(x) else fmt % x


def fin(k):
    """Finiteness of the key AS STORED -- no cast to float, which would
    discard the imaginary part of a phasor (and warn while doing it)."""
    return bool(np.all(np.isfinite(np.asarray(z[k]))))


cap = np.asarray(z["cap"], dtype=float)
rows, cols = (cap.shape if cap.ndim == 2 else (0, 0))
nsteps = int(z["nsteps"])
names = [str(s) for s in np.asarray(z["cap_names"]).ravel()]
agree = bool(z["capture_geometry_agree"])
formed = bool(z["study_station_fit_formed"])
# Did the study RETURN at all?  On a strongly reflecting line its zc path stops
# (no station fit, no reference=...), call_study raises, and every study_* key is
# NaN by construction -- which is NOT the same thing as a geometry disagreement.
study_seen = any(fin(k) for k in ("study_f0", "study_beta", "study_eps_eff",
                                 "study_z0", "study_station_fit_z0"))
print("       cap %r float64, %.1f MB;  rows %d of nsteps %d (stage solves %d)"
      % (cap.shape, cap.nbytes / 1e6, rows, nsteps, want))
print("       cap_names %r" % (names,))
if names != NAMES:
    print("       NAME MISMATCH, expected %r" % (NAMES,))
print("       n_stations %d, n_open %d, ix_port %d, j_centre %d, k_strip %d,"
      " y_half %.17g m"
      % (int(z["n_stations"]), int(z["n_open"]), int(z["ix_port"]),
         int(z["j_centre"]), int(z["k_strip"]), float(z["y_half"])))
print("       station_cells %r" % (list(np.asarray(z["station_cells"]).ravel()),))
print("       band %s .. %s Hz, %d bins;  geometry_agree %s;  station_fit_formed %s"
      % (num(z["band_lo"]), num(z["band_hi"]), int(z["n_bins"]), agree, formed))
for k in ("study_v_stations", "study_i_stations", "study_v_port",
          "study_i_ground_truncated"):
    a = np.asarray(z[k])
    print("       %-24s %r %s" % (k, a.shape, "finite" if fin(k) else "NOT finite"))
print("       study f0 %s Hz, beta %s rad/m, eps_eff %s"
      % (num(z["study_f0"]), num(z["study_beta"]), num(z["study_eps_eff"], "%.6f")))
print("       study z0 %s ohm, station_fit z0 %s +/- %s ohm"
      % (num(z["study_z0"]), num(z["study_station_fit_z0"]),
         num(z["study_station_fit_sigma"])))

hard, soft = [], []
if rows != want or rows != nsteps or cols != len(NAMES):
    hard.append("shape: cap is %dx%d, nsteps %d, this stage solves %d"
                % (rows, cols, nsteps, want))
if not np.all(np.isfinite(cap)):
    hard.append("cap holds %d row(s) with a non-finite entry"
                % int(np.count_nonzero(~np.all(np.isfinite(cap), axis=1))))
if names != NAMES:
    hard.append("cap_names are not the 11 of PREREG s6")
if not agree and study_seen:
    hard.append("capture_geometry_agree is False -- PREREG s7: `cap` is referred"
                " to a different plane/extent than the study's estimators")
elif not agree:
    soft.append("capture_geometry_agree is False AND the study returned nothing,"
                " so PREREG s7's agreement cannot be evaluated on this file")
if extra:
    hard.append("unexpected keys %r" % (extra,))
for k in ("study_f0", "study_beta", "study_eps_eff", "study_z0"):
    if not fin(k):
        soft.append("%s is not finite" % k)
if not formed or [k for k in FIT if not fin(k)]:
    soft.append("the station-impedance fit is absent (formed %s, non-finite %r)"
                % (formed, [k for k in FIT if not fin(k)]))

short = rows < want
if short:
    state, rc = "PARTIAL", 20
elif hard or (soft and mode == "full"):
    state, rc = "FAILED", 21
else:
    state, rc = "CAPTURED", 0
print("VERDICT %s %s" % (label, state))
for r in hard:
    print("        because %s" % r)
for r in soft:
    print("        %s%s" % ("because " if mode == "full" else "WARN    ", r))
if state == "FAILED" and not hard and len(soft) == 1:
    print("        NOTE  the ONE missing value is the station-impedance fit, which"
          " studies forms AFTER")
    print("              the last step and may refuse -- run_pulse.py tolerates exactly"
          " that refusal")
    print("              (emfit/studies.py:4422-4432).  The TRACE is whole; the FILE is"
          " FAILED by")
    print("              PREREG s8's definition, not by the run.")
if not study_seen:
    print("        NOTE  the study returned NOTHING on this run, so every study_*"
          " key is NaN by")
    print("              construction: its zc path stops without a station fit and"
          " without reference=.")
    print("              The 11 columns are still this run's own numbers at the plane"
          " cfg names;")
    print("              whether that is enough for C9/V1 is a PREREG/TE question,"
          " not this script's.  Nothing here has been re-fitted or patched.")
z.close()
raise SystemExit(rc)
PY
}
[ "${DRYRUN:-0}" = "1" ] || { mkdir -p "$OUT" || exit 2; }
echo "-------------------------------------------------------------------------------"
echo "C9/V1 capture: ONE arm (pml) WITH --capture-signals; nothing is analysed here."
echo "  question  : what does the study's OWN port plane measure, per step, raw?"
echo "  prereg    : tools/host/c9/PREREG_V1_CAPTURE.md"
echo "              sha256 a9f42aed24ec38eecd56f074b3153e9ef6b2e360a15dc775ad7aabf2f20bc7c1"
echo "  columns   : 11 per step = 4 station voltages, V_port, I_gnd_full, I_gnd_trunc,"
echo "              4 station currents (studies.py:4068-4085 order, nothing negated)"
echo "  steps     : $WANT_SMOKE smoke, $WANT_FULL full;  dt and the pulse are frozen"
echo "  out dir   : $REPO/$OUT"
echo "  log       : $LOG (live; one meter line every 200 steps)"
echo "  threads   : $_THREADS of $_CORES ($_FROM);  priority: ${_PRIO:-none}"
echo "  smoke npz : $CAP_SMOKE"
echo "  full npz  : $CAP_FULL"
echo "  re-run    : a finished capture is SKIPPED; FORCE=1 overwrites; never deleted."
echo "  NO mid-solve restart: a crash costs ONE FULL $WANT_FULL-STEP SOLVE (PREREG s10)."
echo "-------------------------------------------------------------------------------"
echo "--- 1/3 SMOKE $WANT_SMOKE steps: THE FIRST REAL EXECUTION OF THE CAPTURE PATH ---"
echo "    wiring only (cfg, recorder, 11 columns, the write); it is rewritten every run."
_RUN "smoke" --arm pml --capture-signals --smoke --force --threads "$_THREADS" --out "$OUT"
SST=$?
if [ "${DRYRUN:-0}" = "1" ]; then
    echo "--- 2/3 SOLVE full (skipped in DRYRUN) ---"
    if [ -f "$CAP_FULL" ] && [ "${FORCE:-0}" != "1" ]; then
        echo "  SKIP   $CAP_FULL exists -- FORCE=1 re-runs it."
    else
        _RUN "full" ${FORCE:+$([ "${FORCE:-0}" = "1" ] && echo --force)} --arm pml --capture-signals --nsteps "$WANT_FULL" --threads "$_THREADS" --out "$OUT"
    fi
    echo "--- 3/3 CHECK the npz against PREREG s8 (skipped in DRYRUN) ---"
    echo "DRYRUN=1: nothing solved, nothing written."
    exit 0
fi
echo "SMOKE exit $SST"
if [ "$SST" -ne 0 ]; then
    { echo; echo "########################################################################"
      echo "# ABORT: the smoke stage FAILED (exit $SST) -- NO $WANT_FULL-step solve was started."
      echo "# It walked the whole real path at $WANT_SMOKE steps: wiring, geometry or the"
      echo "# environment, never physics.  Read the traceback, fix it, re-run $0."
      echo "########################################################################"; } >&2
    exit "$SST"
fi
_CHECK "$CAP_SMOKE" "$WANT_SMOKE" smoke smoke || { SRC=$?
    { echo "########################################################################"
      echo "# ABORT: the smoke npz does not hold the capture (exit $SRC) -- NO"
      echo "# $WANT_FULL-step solve was started.  cap, its 11 columns, its names or the"
      echo "# geometry agreement are wrong, so the expensive stage could only reproduce it."
      echo "########################################################################"; } >&2
    exit "$SRC"; }
echo "SMOKE ok: the capture path runs and the 11 columns are in the file."
echo "--- 2/3 SOLVE full: $WANT_FULL steps, arm pml, --capture-signals ---"
if [ -f "$CAP_FULL" ] && [ "${FORCE:-0}" != "1" ]; then
    echo "SKIP   $CAP_FULL exists -- resuming past it.  FORCE=1 re-solves it."
else
    if [ "${FORCE:-0}" = "1" ]; then
        _RUN "full" --force --arm pml --capture-signals --nsteps "$WANT_FULL" --threads "$_THREADS" --out "$OUT"
    else
        _RUN "full" --arm pml --capture-signals --nsteps "$WANT_FULL" --threads "$_THREADS" --out "$OUT"
    fi
    FST=$?
    if [ "$FST" -ne 0 ]; then
        { echo "### ABORT: the full solve FAILED (exit $FST).  There is NO mid-solve resume"
          echo "###        (PREREG s10): fixing the cause and re-running costs another full"
          echo "###        $WANT_FULL-step solve.  The smoke npz is untouched."; } >&2
        exit "$FST"
    fi
fi
echo "--- 3/3 CHECK the npz against PREREG s8 (no impedance state is claimed) ---"
_CHECK "$CAP_FULL" "$WANT_FULL" full full; RC=$?
case "$RC" in
    0)  echo "DONE   CAPTURED -- $CAP_FULL" ;;
    20) echo "DONE   PARTIAL -- fewer than $WANT_FULL rows were taken; $CAP_FULL" ;;
    *)  echo "DONE   FAILED -- read the reasons above; $CAP_FULL" ;;
esac
echo "next: the analysis is NOT this script's -- PREREG s9 leaves E1 vs E2 to the TE ruling."
echo "DONE run_c9_capture.sh elapsed=${SECONDS}s exit=${RC}"
exit "$RC"
