#!/usr/bin/env bash
# tools/host/c9/run_coarse_k6_nc30_nacc3375.sh -- coarse K=6, n_clean 30, n_acc 3375
# (variant nc30, 440x84x33), the ONE run the LOCKED pre-registration authorises
# (docs/design/c6_mesh_convergence_plan.md, sha256 2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d).
# usage: run_coarse_k6_nc30_nacc3375.sh [--threads N] [--out DIR] [--evidence DIR]
#        [--force] [--check] [-h|--help] | exit 0 ok, 2 usage, 3 the prereg is
#        not the locked one, 4 another instance holds the lock, 5 preflight
# =============================================================================
# THE RUN.  nsteps 3375 (the historic nc30 capture was 3200), n_clean 30, so
# n_acc == nsteps: n_warm is forced to 0 for excite='pulse'
# (emfit/studies.py:3362-3363) and --nsteps is a clean CLI override
# (run_pulse.py:793 -> 2088 -> 2138).  dt depends only on the uniform cell
# (emfit/evolve.py:81-85), so dt stays 5.084199652082656e-13 and study_f0 is
# snapped to whole cycles (studies.py:2616-2623) at 10 / (3375 * dt) =
# 5827786408.327288 Hz.
#
#   GATES, in this order and before anything touches an output path:
#     1  the pre-registration is the LOCKED document (sha256)      -> exit 3
#     2  only one instance holds $OUTDIR/.lock (flock -n)           -> exit 4
#     3  the run is not already complete, unless --force            -> exit 0
#   then preflight (the COMPILED kernel is required; the pure-python
#   reference is NOT authorised, run_pulse.py:2158-2164 refuses it) -> exit 5
#
#   COST.  3200 steps took 238.5 s at 6 threads, so 3375 steps is ~251 s.
#   The npz is written in ONE np.savez at the end (run_pulse.py:2269-2270), so
#   there is no partial file to clean up after an interrupted run.
# =============================================================================
set -u
set -o pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)" || exit 2

# --- fixed constants: this run is a SPEC, not a set of knobs ----------------
PREREG=docs/design/c6_mesh_convergence_plan.md
PREREG_SHA=2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d
NSTEPS=3375
DRIVER=tools/host/pulse-reflection/run_pulse.py
VERIFIER=tools/host/c9/verify_c6_coarse_record.py
VARIANT=nc30
RUN_ID=coarse_k6_nc30_nacc3375
THREADS=6
NPZ_NAME=pulse_pml_capture.npz
MANIFEST_NAME=manifest.json
OUTDIR="$REPO/tools/host/c9/out/variants/nc30/nacc3375"
EVID="$REPO/evidence/c6_mesh/coarse_k6_nc30_nacc3375"
LOGDIR="$REPO/tools/host/c9/out/logs"
LOG="$LOGDIR/coarse_k6_nc30_nacc3375.log"
PY="${PY:-python3}"
FORCE=0
CHECK_ONLY=0

# The record's declared facts (from run_pulse.py / emfit, not from a choice).
EXPECT_CELLS=1219680
EXPECT_DT=5.084199652082656e-13
EXPECT_DURATION=1.7159173825778965e-9
EXPECT_STUDY_F0=5827786408.327288

usage() {
    cat <<USAGE
usage: run_coarse_k6_nc30_nacc3375.sh [--threads N] [--out DIR]
                                     [--evidence DIR] [--force] [--check]
  --threads N     solver threads (default $THREADS)
  --out DIR       capture directory (default $OUTDIR)
  --evidence DIR  evidence directory (default $EVID)
  --force         re-run even when the npz and a manifest with exit_code 0
                  exist.  The old npz is MOVED to <npz>.prev-<UTC>, never
                  deleted: a completed record is evidence.
  --check         print the exact command and every derived fact, then exit 0
                  WITHOUT solving and WITHOUT writing the manifest
  -h, --help      this text
env: PY=<interpreter> (default python3); NICE=0 disables the ionice/nice prefix
exit: 0 ok | 2 usage | 3 the pre-registration is not the locked document
      | 4 another invocation holds the lock | 5 preflight (no compiled kernel)
      | otherwise the driver's own status (then the verifier's, if it failed)
USAGE
}

# --- tiny helpers -----------------------------------------------------------
_sha256() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{print $1}'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{print $1}'
    else
        "$PY" -c 'import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$1"
    fi
}

# repo-relative when the path is under $REPO, else the path as given
_rel() {
    case "$1" in
        "$REPO"/*) printf '%s\n' "${1#"$REPO"/}" ;;
        *) printf '%s\n' "$1" ;;
    esac
}

# --- flags ------------------------------------------------------------------
while [ "$#" -gt 0 ]; do
    case "$1" in
        --threads)
            if [ "$#" -lt 2 ]; then
                echo "run_coarse: --threads needs a value" >&2
                usage >&2
                exit 2
            fi
            THREADS="$2"; shift 2 ;;
        --out)
            if [ "$#" -lt 2 ]; then
                echo "run_coarse: --out needs a directory" >&2
                usage >&2
                exit 2
            fi
            OUTDIR="$2"; shift 2 ;;
        --evidence)
            if [ "$#" -lt 2 ]; then
                echo "run_coarse: --evidence needs a directory" >&2
                usage >&2
                exit 2
            fi
            EVID="$2"; shift 2 ;;
        --force) FORCE=1; shift ;;
        --check) CHECK_ONLY=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *)
            echo "run_coarse: unknown flag '$1'" >&2
            usage >&2
            exit 2 ;;
    esac
done

case "$THREADS" in
    ''|*[!0-9]*)
        echo "run_coarse: --threads '$THREADS' is not a positive integer" >&2
        exit 2 ;;
esac
if [ "$THREADS" -lt 1 ]; then
    echo "run_coarse: --threads must be >= 1" >&2
    exit 2
fi

# --out / --evidence are relative to the CALLER's cwd, never to $REPO
case "$OUTDIR" in /*) : ;; *) OUTDIR="$PWD/$OUTDIR" ;; esac
case "$EVID" in /*) : ;; *) EVID="$PWD/$EVID" ;; esac
NPZ="$OUTDIR/$NPZ_NAME"
MANIFEST="$EVID/$MANIFEST_NAME"

# =============================================================================
# GATE 1 -- the pre-registration lock.  This runs BEFORE anything touches an
# output path: a run of a CHANGED plan is not the authorised run at all, so
# there is nothing to report, nothing to lock and nothing to skip.
# =============================================================================
if [ ! -f "$REPO/$PREREG" ]; then
    echo "===============================================================" >&2
    echo " REFUSING TO RUN: the pre-registration is missing" >&2
    echo "   file     : $REPO/$PREREG" >&2
    echo "   expected : $PREREG_SHA" >&2
    echo "===============================================================" >&2
    exit 3
fi
GOT_PREREG_SHA="$(_sha256 "$REPO/$PREREG")"
if [ "$GOT_PREREG_SHA" != "$PREREG_SHA" ]; then
    echo "===============================================================" >&2
    echo " REFUSING TO RUN: THE PRE-REGISTRATION IS NOT THE LOCKED ONE" >&2
    echo "===============================================================" >&2
    echo "   file     : $REPO/$PREREG" >&2
    echo "   expected : $PREREG_SHA" >&2
    echo "   actual   : $GOT_PREREG_SHA" >&2
    echo " The locked plan is the sole authority for this one run.  If the" >&2
    echo " document was edited, it must be re-locked and re-reviewed FIRST;" >&2
    echo " this script will not take a single step against a changed plan." >&2
    echo "===============================================================" >&2
    exit 3
fi

# =============================================================================
# GATE 2 -- one instance only.  The lock file lives in the capture directory,
# which is created here (and only here) because the lock needs somewhere to
# live; the kernel drops the lock when this process exits, however it exits.
# =============================================================================
mkdir -p "$OUTDIR" || { echo "run_coarse: cannot create $OUTDIR" >&2; exit 4; }
exec {LOCK_FD}>"$OUTDIR/.lock" || {
    echo "run_coarse: cannot open $OUTDIR/.lock" >&2
    exit 4
}
if ! flock -n "$LOCK_FD"; then
    echo "another invocation holds the lock ($OUTDIR/.lock) -- nothing was run" >&2
    exit 4
fi

# =============================================================================
# GATE 3 -- already done?  An npz plus a manifest recording exit_code 0 is a
# finished run: report it and stop.  --force re-runs, moving the old npz to
# <npz>.prev-<UTC> (moved, never deleted).  Under --check nothing is moved:
# --check reports, so the derived facts are printed instead.
# =============================================================================
if [ -f "$NPZ" ] && [ -f "$MANIFEST" ]; then
    MAN_EXIT="$("$PY" -c 'import json,sys
try:
    print(json.load(open(sys.argv[1])).get("exit_code"))
except Exception:
    print("?")' "$MANIFEST" 2>/dev/null)"
    if [ "$MAN_EXIT" = "0" ]; then
        if [ "$CHECK_ONLY" -eq 1 ]; then
            echo "NOTE: this run is ALREADY COMPLETE (manifest exit_code 0);"
            echo "      --check reports only, so its facts are printed below."
        elif [ "$FORCE" -eq 1 ]; then
            STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
            mv "$NPZ" "$NPZ.prev-$STAMP" || {
                echo "run_coarse: cannot move $NPZ aside" >&2
                exit 4
            }
            echo "RE-RUNNING (--force): the completed npz was moved, not deleted:"
            echo "  old npz -> $NPZ.prev-$STAMP"
        else
            echo "ALREADY COMPLETE: $NPZ"
            echo "  manifest : $MANIFEST (exit_code 0)"
            echo "  sha256   : $(_sha256 "$NPZ")"
            echo "  nothing was run.  --force re-runs (the old npz is moved aside)."
            exit 0
        fi
    fi
fi

# =============================================================================
# PREFLIGHT -- directories, interpreter, BLAS thread caps, engine probe.
# =============================================================================
for _d in "$OUTDIR" "$EVID" "$LOGDIR"; do
    mkdir -p "$_d" || { echo "preflight: cannot create $_d" >&2; exit 5; }
done
unset _d

# The environment the historic harness used (tools/host/c9/run_c9_variant.sh):
# the built kernel first, then the repo; the venv's site-packages, when it
# exists, in front (that is where numpy lives on this host).
SITE="$REPO/.venv/lib/python3.12/site-packages"
if [ -d "$SITE" ]; then
    PYTHONPATH="$SITE:$REPO/build/cpp:$REPO"
else
    PYTHONPATH="$REPO/build/cpp:$REPO"
fi
export PYTHONPATH
export OMP_NUM_THREADS="$THREADS"
export MKL_NUM_THREADS="$THREADS"
export OPENBLAS_NUM_THREADS="$THREADS"
export NUMEXPR_NUM_THREADS="$THREADS"

# ionice -c3 nice -n 19 when BOTH exist, else nice -n 19 when it exists, else
# nothing.  NICE=0 disables the prefix entirely.
PRIO=()
if [ "${NICE:-1}" != "0" ]; then
    if command -v ionice >/dev/null 2>&1 && command -v nice >/dev/null 2>&1; then
        PRIO=(ionice -c3 nice -n 19)
    elif command -v nice >/dev/null 2>&1; then
        PRIO=(nice -n 19)
    fi
fi
if [ "${#PRIO[@]}" -gt 0 ]; then
    PRIO_TXT="${PRIO[*]}"
else
    PRIO_TXT="none"
fi

PY_VERSION="$("$PY" -V 2>&1)"
NUMPY_VERSION="$("$PY" -c 'import numpy; print(numpy.__version__)' 2>&1)"
MY_HOSTNAME="$(hostname 2>/dev/null || echo '?')"
NPROC="$(nproc 2>/dev/null || echo '?')"

echo "==============================================================="
echo "PREFLIGHT  $RUN_ID"
echo "  repo       : $REPO"
echo "  python     : $PY -> $PY_VERSION"
echo "  numpy      : $NUMPY_VERSION"
echo "  hostname   : $MY_HOSTNAME"
echo "  nproc      : $NPROC"
echo "  threads    : $THREADS (OMP/MKL/OPENBLAS/NUMEXPR)"
echo "  priority   : $PRIO_TXT"
echo "  PYTHONPATH : $PYTHONPATH"
echo "  prereg sha : $GOT_PREREG_SHA (locked)"

PROBE_CMD='import emfit.evolve as e; print(e.engine_report())'
echo "  engine probe: $PY -c '$PROBE_CMD'"
ENGINE_REPORT="$("$PY" -c "$PROBE_CMD" 2>&1)"
PROBE_RC=$?
if [ "$PROBE_RC" -ne 0 ]; then
    echo "  engine probe FAILED (exit $PROBE_RC):" >&2
    echo "$ENGINE_REPORT" >&2
    echo "preflight: the solve needs the COMPILED kernel; the pure-python" >&2
    echo "           reference is NOT authorised for this run.  Nothing ran." >&2
    exit 5
fi
echo "  engine     : $ENGINE_REPORT"
case "$ENGINE_REPORT" in
    *"'step_engine': 'cpp'"*) : ;;
    *)
        echo "preflight: the engine probe did not report step_engine 'cpp':" >&2
        echo "           $ENGINE_REPORT" >&2
        echo "           the pure-python reference is NOT authorised.  Nothing ran." >&2
        exit 5 ;;
esac

# --- ARGV: the historic command, plus this run's own identity ---------------
ARGV=(--arm pml --variant "$VARIANT" --capture-signals --nsteps "$NSTEPS"
      --threads "$THREADS" --out "$OUTDIR")
if [ "$FORCE" -eq 1 ]; then
    ARGV+=(--force)
fi

FULLCMD=()
if [ "${#PRIO[@]}" -gt 0 ]; then
    FULLCMD+=("${PRIO[@]}")
fi
FULLCMD+=("$PY" -u "$DRIVER" "${ARGV[@]}")

CMD_DISPLAY=""
for _a in "${FULLCMD[@]}"; do
    CMD_DISPLAY+="$(printf '%q' "$_a") "
done
unset _a

# --- the log is kept, not clobbered -----------------------------------------
if [ -f "$LOG" ]; then
    if [ "$CHECK_ONLY" -eq 1 ]; then
        echo "  log        : $LOG (--check: NOT rotated; a real run renames it)"
    else
        LOG_STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
        mv "$LOG" "$LOG.prev-$LOG_STAMP" || {
            echo "run_coarse: cannot move $LOG aside" >&2
            exit 5
        }
        echo "  log        : the previous log was kept as $LOG.prev-$LOG_STAMP"
    fi
fi

# =============================================================================
# --check: the exact command and every derived fact, and NOTHING else.  No
# solve, no npz, no manifest.
# =============================================================================
if [ "$CHECK_ONLY" -eq 1 ]; then
    echo ""
    echo "CHECK ONLY -- nothing will be solved, no npz and no manifest written."
    echo ""
    echo "the exact command that would run:"
    echo "  cd $REPO && $CMD_DISPLAY"
    echo ""
    echo "derived facts:"
    echo "  pre-registration sha256 : OK ($GOT_PREREG_SHA)"
    echo "  python                  : $PY_VERSION"
    echo "  numpy                   : $NUMPY_VERSION"
    echo "  engine report           : $ENGINE_REPORT"
    echo "  cells                   : 440 * 84 * 33 = $EXPECT_CELLS"
    echo "  expected dt             : $EXPECT_DT s"
    echo "  expected duration       : $EXPECT_DURATION s (nsteps * dt)"
    echo "  expected study_f0       : $EXPECT_STUDY_F0 Hz (10 / (nsteps * dt))"
    echo "  npz would be            : $NPZ"
    echo "  manifest would be       : $MANIFEST"
    echo "  log would be            : $LOG"
    echo "  cost                    : ~251 s at 6 threads (3200 steps took 238.5 s)"
    exit 0
fi

echo ""
echo "watch progress with: tail -f $LOG"
echo "the driver prints one meter line every 200 steps (~15 s at $THREADS threads);"
echo "steps 3201-3375 are silent -- the next thing you see is the npz write."
echo ""

cd "$REPO" || { echo "run_coarse: cannot cd $REPO" >&2; exit 2; }
START_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
START_EPOCH="$(date -u +%s)"
"${FULLCMD[@]}" 2>&1 | tee "$LOG"
EXIT_CODE=${PIPESTATUS[0]}
END_EPOCH="$(date -u +%s)"
END_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
WALL_SECONDS=$((END_EPOCH - START_EPOCH))
echo ""
echo "solve exit $EXIT_CODE after $WALL_SECONDS s ($START_UTC -> $END_UTC)"

# =============================================================================
# VERIFY -- a run whose record fails verification is NOT a completed run.
# =============================================================================
VERIFY_EXIT=""
if [ "$EXIT_CODE" -eq 0 ]; then
    if [ ! -f "$NPZ" ]; then
        echo "run_coarse: the driver exited 0 but there is no $NPZ" >&2
        VERIFY_EXIT=99
    else
        echo ""
        echo "verifying the record: $PY $REPO/$VERIFIER $NPZ"
        "$PY" "$REPO/$VERIFIER" "$NPZ" > "$EVID/verify_stdout.txt" 2>&1
        VERIFY_EXIT=$?
        cat "$EVID/verify_stdout.txt"
        cat "$EVID/verify_stdout.txt" >> "$LOG"
        echo ""
        echo "verifier exit $VERIFY_EXIT (its stdout is kept at"
        echo "  $EVID/verify_stdout.txt and appended to the log)"
    fi
fi

# --- the evidence directory is self-contained: its own copy of the log ------
cp "$LOG" "$EVID/run.log" || echo "run_coarse: could not copy $LOG to $EVID/run.log" >&2
EVID_LOG_SHA=""
if [ -f "$EVID/run.log" ]; then
    EVID_LOG_SHA="$(_sha256 "$EVID/run.log")"
fi

NPZ_BYTES=""
NPZ_SHA=""
if [ -f "$NPZ" ]; then
    NPZ_BYTES="$(wc -c < "$NPZ" | tr -d ' ')"
    NPZ_SHA="$(_sha256 "$NPZ")"
fi
LOG_BYTES=""
LOG_SHA=""
if [ -f "$LOG" ]; then
    LOG_BYTES="$(wc -c < "$LOG" | tr -d ' ')"
    LOG_SHA="$(_sha256 "$LOG")"
fi

ARGV_JSON="$("$PY" -c 'import json,sys; print(json.dumps(sys.argv[1:]))' "${ARGV[@]}")"
OUTDIR_REL="$(_rel "$OUTDIR")"
NPZ_REL="$(_rel "$NPZ")"
LOG_REL="$(_rel "$LOG")"

export RUN_ID VARIANT THREADS PREREG_SHA ENGINE_REPORT PY_VERSION \
       NUMPY_VERSION MY_HOSTNAME NPROC START_UTC END_UTC WALL_SECONDS \
       EXIT_CODE VERIFY_EXIT NPZ_BYTES NPZ_SHA LOG_BYTES LOG_SHA \
       EVID_LOG_SHA ARGV_JSON OUTDIR_REL NPZ_REL LOG_REL PREREG DRIVER

"$PY" - "$EVID/$MANIFEST_NAME" <<'PYMANIFEST'
import json
import os
import sys

env = os.environ


def _int(name):
    raw = env.get(name, "")
    if raw in ("", "?", "NA", "None"):
        return None
    try:
        return int(raw)
    except ValueError:
        return None


manifest = {
    "run_id": env["RUN_ID"],
    "variant": env["VARIANT"],
    "argv": json.loads(env["ARGV_JSON"]),
    "driver": env["DRIVER"],
    "preregistration": env["PREREG"],
    "preregistration_sha256": env["PREREG_SHA"],
    "threads": _int("THREADS"),
    "outdir": env["OUTDIR_REL"],
    "npz_path": env["NPZ_REL"],
    "npz_bytes": _int("NPZ_BYTES"),
    "npz_sha256": env.get("NPZ_SHA") or None,
    "log_path": env["LOG_REL"],
    "log_bytes": _int("LOG_BYTES"),
    "log_sha256": env.get("LOG_SHA") or None,
    "start_utc": env["START_UTC"],
    "end_utc": env["END_UTC"],
    "wall_seconds": _int("WALL_SECONDS"),
    "exit_code": _int("EXIT_CODE"),
    "verify_exit_code": _int("VERIFY_EXIT"),
    "engine_report": env["ENGINE_REPORT"],
    "python_version": env["PY_VERSION"],
    "numpy_version": env["NUMPY_VERSION"],
    "hostname": env["MY_HOSTNAME"],
    "nproc": _int("NPROC"),
    "expected": {
        "dt": 5.084199652082656e-13,
        "duration": 1.7159173825778965e-9,
        "study_f0": 5827786408.327288,
        "cells": 440 * 84 * 33,
        "nx": 440,
        "ny": 84,
        "nz": 33,
        "n_clean": 30,
        "nsteps": 3375,
    },
    "declared_analysis_frequency_hz": 5827786408.327288,
    "evidenced_log_sha256": env.get("EVID_LOG_SHA") or None,
}

with open(sys.argv[1], "w") as fh:
    json.dump(manifest, fh, indent=2, sort_keys=True)
    fh.write("\n")
print("manifest: %s (%d keys)" % (sys.argv[1], len(manifest)))
PYMANIFEST

echo ""
echo "==============================================================="
echo "RESULT   $RUN_ID"
echo "  npz      : $NPZ"
echo "  npz bytes: ${NPZ_BYTES:-none}"
echo "  npz sha256: ${NPZ_SHA:-none}"
echo "  log      : $LOG"
echo "  evidence : $EVID (manifest.json, run.log, verify_stdout.txt)"
echo "  exit     : solve ${EXIT_CODE}, verify ${VERIFY_EXIT:-not run}"
echo "==============================================================="

if [ "$EXIT_CODE" -ne 0 ]; then
    echo "NOT A COMPLETED RUN: the solve exited $EXIT_CODE" >&2
    exit "$EXIT_CODE"
fi
if [ "${VERIFY_EXIT:-99}" != "0" ]; then
    echo "NOT A COMPLETED RUN: verify_c6_coarse_record.py exited ${VERIFY_EXIT:-99}" >&2
    exit "${VERIFY_EXIT:-1}"
fi
echo "COMPLETE: $RUN_ID -- the record passed every hard check."
exit 0
