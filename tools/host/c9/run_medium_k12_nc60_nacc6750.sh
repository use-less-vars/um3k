#!/usr/bin/env bash
# tools/host/c9/run_medium_k12_nc60_nacc6750.sh -- medium K=12, n_clean 60,
# n_acc 6750 (variant k12nc60, 880x168x66), the ONE medium run the LOCKED
# pre-registration authorises (docs/design/c6_mesh_convergence_plan.md, sha256
# 2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d).
# usage: run_medium_k12_nc60_nacc6750.sh [--check] [-h|--help]
# =============================================================================
# THE RUN.  nsteps 6750, n_clean 60, so n_acc == nsteps: n_warm is forced to 0
# for excite='pulse' (emfit/studies.py:3362-3363) and --nsteps is a clean CLI
# override (run_pulse.py:793).  The variant box declares
# dt = 2.542099826041281e-13 s, which check_variant_dt() holds BOTH to the CFL
# number the solver re-derives from the box's own cell
# (0.99*cell/(c0*sqrt(3))) AND to DT_FROZEN/2 (run_pulse.py:1454-1493); the
# record is analysed at 10 / (6750 * dt) = 5827786408.327395 Hz, which is the
# verifier's EXPECTED_F0 = 5827786408.327288, 1.85e-14 away relatively (the
# pin's tolerance is 1e-9).
#
# This runner takes NO knobs.  The plan names one command; anything that could
# move the box, the step count, the thread count or the output path is
# REFUSED (exit 2) rather than honoured, because a "medium run" with a moved
# constant is not the authorised medium run.
#
#   GATES, in this order, every one of them read-only:
#     1  the pre-registration is the LOCKED document (sha256)        -> exit 3
#     2  the pinned spec is self-consistent (nx = n_pml + n_ref +
#        n_line, ny = 2*n_pml + n_strip + 2*n_clean, span 108 mm,
#        nsteps*dt = the coarse duration, ...)                        -> exit 6
#     3  the driver is the pinned file.  The sha256 below is the
#        LOAD-BEARING identity and is always required.  The commit is
#        provenance, not identity: when git is usable the driver must
#        be clean, the last commit that TOUCHED it is recorded, and the
#        BLOB at that commit must hash to the pin; HEAD is recorded
#        and never compared.  Without git the commit is DECLARED
#        (git_available false in the manifest), not fatal           -> exit 8
#     4  the CHECKOUT agrees with the pin: run_pulse.py's
#        VARIANT_BOXES[k12nc60], its check_variant_dt(), and
#        verify_c6_medium_record.py's constants                     -> exit 6
#     5  the COMPILED kernel is importable, and its .so is hashed     -> exit 5
#     6  one instance only (flock -n on $OUTDIR/.lock)                -> exit 4
#     7  the record is not already there.  A completed record (manifest
#        record_state completed_and_verified, exit_code 0, verifier
#        passes) -> exit 0; nothing there at all -> the run proceeds.
#        An npz that IS there with anything else -- no manifest, a
#        manifest that still says declared_solve_pending, a failed
#        state, an unclassifiable state -- is REFUSED, never
#        overwritten and never moved                            -> exit 7
#        An ABSENT npz with leftovers in the evidence directory is NOT
#        a record: that is the debris an attempt leaves when it dies
#        before the npz exists (an OOM kill 40 s in).  It is MOVED into
#        evidence_dir/attempts/attempt_<UTCSTAMP>/ and the run goes on
#        as if the directory had been empty; if that archive cannot be
#        made the run stops and nothing is deleted            -> exit 7
#
# COST.  The coarse rung (1,219,680 cells, 3375 steps) took 308 s wall at 6
# threads and produced study_f0 5827786408.327288.  This rung is 9,757,440
# cells (8.0x) over 6750 steps (2.0x), i.e. 16.0x the coarse rung's cell-steps,
# so ~4900 s (~82 min) IF cost scales as cells x steps.  It may not: a 2x twin of
# this study (same cell, same PML, ny 120) is on record taking 24323 s for 7500
# steps, which the locked plan quotes as "6 h 45 m measured" (sections 4 and 11),
# so a multi-hour runtime is possible and 82 min is the optimistic end.  OOM is
# also a real hazard at this size: an earlier 2x twin died with exit -9 (SIGKILL/
# OOM) at a comparable size.  The npz is written in ONE np.savez of the whole
# payload (run_pulse.py:2470), so there is no partial file to clean up.
# =============================================================================
set -u
set -o pipefail

# No bytecode in the repo.  The importlib gate (gate_checkout, and the two
# MEDIUM_NPZ_PATH/OUT_DIR probes) imports run_pulse.py and
# verify_c6_medium_record.py BY PATH, and a source-file loader caches the
# result as <dir>/__pycache__/<name>.cpython-312.pyc -- inside the repository.
# A checkout that the pin hashes byte for byte must not grow files as a side
# effect of being checked, so every python this script starts is told not to
# write bytecode.  Exported, not merely set, because it must reach the driver
# and the verifier as well.
export PYTHONDONTWRITEBYTECODE=1

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)" || exit 2

# --- fixed constants: this run is a SPEC, not a set of knobs ----------------
PREREG=docs/design/c6_mesh_convergence_plan.md
PREREG_SHA=2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d
NSTEPS=6750
DRIVER=tools/host/pulse-reflection/run_pulse.py
DRIVER_SHA=964954d5ee8e881373d40366fe541086fc8c973f955f4792d49585fa7f7a2ef8
VERIFIER=tools/host/c9/verify_c6_medium_record.py
VARIANT=k12nc60
ARM=pml
RUN_ID=medium_k12_nc60_nacc6750
THREADS=6
NPZ_NAME=pulse_pml_capture.npz
MANIFEST_NAME=manifest.json
OUTDIR="$REPO/tools/host/c9/out/variants/k12nc60/nacc6750"
EVID="$REPO/evidence/c6_mesh/$RUN_ID"
LOGDIR="$REPO/tools/host/c9/out/logs"
LOG="$LOGDIR/$RUN_ID.log"
NPZ="$OUTDIR/$NPZ_NAME"
MANIFEST="$EVID/$MANIFEST_NAME"
PY="${PY:-python3}"
CHECK_ONLY=0

# --- the record's state labels.  A run is DECLARED before it is solved and the
# manifest carries which of these four states it is in, so a complete npz can
# never be left behind without a manifest that declares it (the driver writes
# the record in one np.savez and this wrapper writes the manifest after it; a
# wrapper that died in between, or a manifest write that raised, would otherwise
# leave an unverifiable record and this run is authorised exactly once).
RECORD_PENDING=declared_solve_pending
RECORD_DONE=completed_and_verified
RECORD_FAILED_SOLVE=solve_failed
RECORD_FAILED_VERIFY=verification_failed

# --- the pinned spec (plan section 3, K = 12 row; the box is these numbers) --
P_VARIANT=k12nc60
P_CELL=1.3333333333333333e-04
P_DT=2.542099826041281e-13
P_EPS_R=1.0
P_NSUB=12
P_NPML=12
P_NSTRIP=24
P_NCLEAN=60
P_NREF=2
P_NAIR=54
P_NTOP=0
P_NLINE=866
P_NX=880
P_NY=168
P_NZ=66
P_IXPORT=14
P_KSTRIP=12
P_JCENTRE=84
P_YHALF=0.009600000000000001
P_XFIRST=36
P_XLAST=846
P_NSTATIONS=811
P_STATIONS="36,120,240,400"
P_WARM=2400
P_ACC=1350
P_SPAN=0.108
P_DURATION=1.7159173825778647e-9
P_F0=5827786408.327288
P_COARSE_NPZ=tools/host/c9/out/variants/nc30/nacc3375/pulse_pml_capture.npz

usage() {
    cat <<USAGE
usage: run_medium_k12_nc60_nacc6750.sh [--check] [-h|--help]
  --check         run every gate, print the exact command and every derived
                  fact, then exit 0 WITHOUT solving, without creating a
                  directory, without taking the lock and without writing the
                  manifest.
  -h, --help      this text
There are no knobs: the plan names one run, so --threads/--out/--nsteps/
--variant/--force are REFUSED (exit 2) rather than honoured.
env: PY=<interpreter> (default python3); NICE=0 disables the ionice/nice prefix
exit: 0 ok | 2 usage | 3 the pre-registration is not the locked document
      | 4 another invocation holds the lock | 5 no compiled kernel
      | 6 the checkout does not agree with the pinned spec
      | 7 a stale/unaccepted record is present (no record is moved), or the
      |   leftovers of an earlier attempt could not be archived (nothing deleted)
      | 8 the driver identity cannot be established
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

_banner() {
    echo "==============================================================="
}
_warn() {
    _banner >&2
    while [ "$#" -gt 0 ]; do echo " $1" >&2; shift; done
    _banner >&2
}

export PYTHONPATH
export OMP_NUM_THREADS="$THREADS"
export MKL_NUM_THREADS="$THREADS"
export OPENBLAS_NUM_THREADS="$THREADS"
export NUMEXPR_NUM_THREADS="$THREADS"

# --- flags ------------------------------------------------------------------
while [ "$#" -gt 0 ]; do
    case "$1" in
        --check) CHECK_ONLY=1; shift ;;
        -h|--help) usage; exit 0 ;;
        --force|--out|--nsteps|--variant|--threads|--f-pulse|--arm|--tag)
            echo "run_medium: '$1' is not a knob this run has: the plan names" >&2
            echo "            ONE command, so overriding a constant here would" >&2
            echo "            produce a record that is not the authorised one." >&2
            usage >&2
            exit 2 ;;
        *)
            echo "run_medium: unknown argument '$1'" >&2
            usage >&2
            exit 2 ;;
    esac
done

# =============================================================================
# GATE 1 -- the pre-registration lock.  A run of a CHANGED plan is not the
# authorised run at all, so this is checked before anything else is derived.
# =============================================================================
gate_prereg() {
    if [ ! -f "$REPO/$PREREG" ]; then
        echo "  prereg     : $PREREG (MISSING)"
        return 1
    fi
    GOT_PREREG_SHA="$(_sha256 "$REPO/$PREREG")"
    if [ "$GOT_PREREG_SHA" != "$PREREG_SHA" ]; then
        echo "  prereg     : sha256 $GOT_PREREG_SHA != locked $PREREG_SHA"
        return 1
    fi
    echo "  prereg     : $PREREG sha256 $GOT_PREREG_SHA (locked)"
    return 0
}

# =============================================================================
# GATE 2 -- the pinned spec is self-consistent.  Every field of the box is tied
# to the builder's own rules (run_pulse.py:1404-1423, check_mesh_variant()) and
# the rung's invariants to the coarse rung, so a typo in the pin cannot reach
# the solve.
# =============================================================================
gate_pin() {
    PIN_PY - <<'PYPIN'
import math
import os
import sys

env = os.environ


def f(name):
    return float(env[name])


def i(name):
    return int(env[name])


c0 = 299792458.0                      # emfit.materials.C0, cfl_dt's default
cell = f("P_CELL")
dt = f("P_DT")
nsteps = i("NSTEPS")
bad = []


def need(ok, name, expected, actual):
    if ok:
        print("  pin        : OK   %s" % name)
    else:
        print("  pin        : FAIL %s -- expected %r, actual %r"
              % (name, expected, actual))
        bad.append((name, expected, actual))


nx, ny, nz = i("P_NX"), i("P_NY"), i("P_NZ")
n_pml, n_ref = i("P_NPML"), i("P_NREF")
n_strip, n_clean, n_air = i("P_NSTRIP"), i("P_NCLEAN"), i("P_NAIR")
n_line, n_top, n_sub = i("P_NLINE"), i("P_NTOP"), i("P_NSUB")
ix_port, k_strip, j_centre = i("P_IXPORT"), i("P_KSTRIP"), i("P_JCENTRE")
x_first, x_last = i("P_XFIRST"), i("P_XLAST")
n_stations = i("P_NSTATIONS")
stations = [int(s) for s in env["P_STATIONS"].split(",")]

need(nx == n_pml + n_ref + n_line,
     "nx == n_pml + n_ref + n_line",
     n_pml + n_ref + n_line, nx)
need(ny == 2 * n_pml + n_strip + 2 * n_clean,
     "ny == 2*n_pml + n_strip + 2*n_clean",
     2 * n_pml + n_strip + 2 * n_clean, ny)
need(nz == n_sub + n_air + n_top == 66,
     "nz == n_sub + n_air + n_top == 66 (run_pulse.py:1411-1413)",
     "66 (n_sub + n_air + n_top = %d)" % (n_sub + n_air + n_top), nz)
need(ix_port == n_pml + n_ref,
     "ix_port == n_pml + n_ref", n_pml + n_ref, ix_port)
need(j_centre == n_pml + n_clean + n_strip // 2 == ny // 2,
     "j_centre == n_pml + n_clean + n_strip//2 == ny//2",
     "n_pml + n_clean + n_strip//2 = %d, ny // 2 = %d"
     % (n_pml + n_clean + n_strip // 2, ny // 2), j_centre)
need(n_stations == x_last - x_first + 1,
     "n_stations == x_last - x_first + 1",
     x_last - x_first + 1, n_stations)
need(len(stations) == 4 and stations == sorted(stations)
     and stations[0] >= x_first and stations[-1] <= x_last,
     "stations inside [%d, %d], 4 of them, increasing" % (x_first, x_last),
     "4 increasing stations within [%d, %d]" % (x_first, x_last), stations)
need(n_top == 0 and n_air > 0, "n_top == 0 and n_air > 0",
     "n_top = 0, n_air > 0", "n_top = %d, n_air = %d" % (n_top, n_air))
need(n_sub == 12, "n_sub == 12", 12, n_sub)
need(k_strip == 12, "k_strip == 12", 12, k_strip)

span = (x_last - x_first) * cell
need(abs(span - f("P_SPAN")) <= 1e-12 * f("P_SPAN"),
     "(x_last - x_first) * cell == P_SPAN",
     "%.12f mm" % (f("P_SPAN") * 1e3), "%.12f mm" % (span * 1e3))
duration = nsteps * dt
need(abs(duration - f("P_DURATION")) <= 1e-12 * f("P_DURATION"),
     "nsteps * dt == P_DURATION (the coarse rung's own duration)",
     "%.17e s" % f("P_DURATION"), "%.17e s" % duration)
f0 = 10.0 / duration
need(abs(f0 - f("P_F0")) <= 1e-9 * f("P_F0"),
     "10 / (nsteps * dt) == EXPECTED_F0",
     "%.6f Hz" % f("P_F0"), "%.6f Hz" % f0)

cfl = 0.99 / (c0 * math.sqrt(3.0 / cell ** 2))
need(abs(dt - cfl) <= 1e-12 * cfl,
     "dt == 0.99*cell/(c0*sqrt(3))", "%.17e" % cfl, "%.17e" % dt)
frozen_half = 5.084199652082656e-13 / 2.0
need(abs(dt - frozen_half) <= 1e-12 * frozen_half,
     "dt == DT_FROZEN/2", "%.17e" % frozen_half, "%.17e" % dt)

npz_rel = env["NPZ_REL"]
need(npz_rel == env["VERIFIER_MEDIUM_NPZ_PATH"],
     "output npz == verify_c6_medium_record.py MEDIUM_NPZ_PATH",
     env["VERIFIER_MEDIUM_NPZ_PATH"], npz_rel)
need(npz_rel != env["P_COARSE_NPZ"],
     "output npz is not the coarse rung's record",
     "anything but %s" % env["P_COARSE_NPZ"], npz_rel)
need(env["OUTDIR_REL"] != env["DRIVER_OUT_DIR"],
     "output dir is not the frozen configuration's --out",
     "anything but %s" % env["DRIVER_OUT_DIR"], env["OUTDIR_REL"])

if bad:
    print("  pin        : %d statement(s) FAILED" % len(bad))
    for name, expected, actual in bad:
        print("  pin        :   FAILED -- %s: expected %r, actual %r"
              % (name, expected, actual))
    sys.exit(1)
print("  pin        : OK (every field tied to the builder's own rules)")
sys.exit(0)
PYPIN
}

# =============================================================================
# GATE 3 -- the driver that RUNS is the pinned file.  TWO identities, only ONE
# of them load-bearing:
#   * the driver's sha256 is what actually runs, so it is held to the pin
#     unconditionally -- a driver that moved is exit 8, full stop;
#   * the commit is PROVENANCE, not identity.  The question it answers is "which
#     commit holds the bytes that run", NOT "where is HEAD now": a commit made
#     after the driver (this runner itself, any other file) moves HEAD and says
#     nothing about the driver.  So, when git is USABLE (a binary on PATH that
#     also resolves a repository at $REPO):
#       - the driver must be CLEAN against the work tree (exit 8 if not);
#       - DRIVER_COMMIT is the last commit that touched the driver (exit 8 if
#         none resolves);
#       - the BLOB at that commit must hash to the pin (exit 8 if not) -- THIS
#         is the proof, and it is taken with cat-file blob, the commit's bytes,
#         not with `show`, which would apply working-tree filters;
#       - HEAD is recorded beside it and NEVER compared; if DRIVER_COMMIT does
#         not begin with the declared 0b1e5ea a LOUD note is printed and the
#         run carries on, because the blob hash has already settled identity.
#     When git is NOT usable -- a container with no git, an exported tree -- the
#     commit is DECLARED and recorded as declared (git_available false), never
#     invented, never fatal: the sha256 above already binds the code.
# --check and the real run take this SAME path: no divergence, so a container
# without git can still reach every other gate.
# =============================================================================
gate_driver() {
    GIT_AVAILABLE=false
    DECLARED_COMMIT=0b1e5ea
    DRIVER_COMMIT=""
    HEAD_COMMIT=""
    GATE3_REASON="the driver identity did not resolve"
    if [ ! -f "$REPO/$DRIVER" ]; then
        GATE3_REASON="the driver file is missing"
        echo "  driver     : $DRIVER (MISSING)"
        return 1
    fi
    GOT_DRIVER_SHA="$(_sha256 "$REPO/$DRIVER")"
    if [ "$GOT_DRIVER_SHA" != "$DRIVER_SHA" ]; then
        GATE3_REASON="the driver's sha256 is not the pinned hash"
        echo "  driver     : sha256 $GOT_DRIVER_SHA != pinned $DRIVER_SHA"
        echo "               the driver has moved since this runner was pinned:"
        echo "               REPORT it, never re-pin the runner to match"
        return 1
    fi
    echo "  driver     : $DRIVER sha256 $GOT_DRIVER_SHA (pinned, load-bearing)"

    # --- is git usable?  A binary on PATH is not enough: it must also resolve a
    # --- repository at $REPO, or every git answer below would be noise.
    GIT_USABLE=false
    if command -v git >/dev/null 2>&1 \
            && git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1; then
        GIT_USABLE=true
    fi
    if [ "$GIT_USABLE" != true ]; then
        DRIVER_COMMIT="$DECLARED_COMMIT"
        echo "  commit     : declared $DECLARED_COMMIT (no usable git here: no rev-parse --git-dir) -- the driver sha256 is the load-bearing identity"
        export GIT_AVAILABLE DECLARED_COMMIT DRIVER_COMMIT HEAD_COMMIT
        return 0
    fi
    GIT_AVAILABLE=true

    # --- the driver must be exactly what its commit says: an uncommitted edit
    # --- would make the recorded commit name bytes that never ran.
    git -C "$REPO" diff --quiet -- "$DRIVER"
    DIFF_RC=$?
    if [ "$DIFF_RC" -eq 1 ]; then
        GATE3_REASON="the driver has uncommitted modifications"
        echo "  driver     : git reports UNCOMMITTED MODIFICATIONS to $DRIVER"
        echo "               a dirty driver cannot be named by any commit"
        return 1
    elif [ "$DIFF_RC" -ne 0 ]; then
        GATE3_REASON="git diff --quiet failed (exit $DIFF_RC)"
        echo "  driver     : 'git diff --quiet -- $DRIVER' failed (exit $DIFF_RC)"
        echo "               the work tree could not be compared to the commit"
        return 1
    fi

    DRIVER_COMMIT="$(git -C "$REPO" log -1 --format=%H -- "$DRIVER" 2>/dev/null)"
    if [ -z "$DRIVER_COMMIT" ]; then
        GATE3_REASON="no commit touches the driver"
        echo "  commit     : 'git log -1 -- $DRIVER' named no commit"
        return 1
    fi

    # --- the identity that matters: the BLOB at that commit, byte for byte.
    BLOB_SHA="$(git -C "$REPO" cat-file blob "$DRIVER_COMMIT:$DRIVER" 2>/dev/null \
        | "$PY" -c 'import hashlib,sys;print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())' 2>/dev/null)"
    if [ "$BLOB_SHA" != "$DRIVER_SHA" ]; then
        GATE3_REASON="the blob at $DRIVER_COMMIT:$DRIVER does not hash to the pin"
        echo "  driver     : blob $DRIVER_COMMIT:$DRIVER hashes to ${BLOB_SHA:-?},"
        echo "               not the pinned $DRIVER_SHA"
        return 1
    fi

    # --- HEAD is RECORDED, never compared: it is where the checkout stands now.
    HEAD_COMMIT="$(git -C "$REPO" rev-parse HEAD 2>/dev/null)"
    echo "  commit     : $DRIVER_COMMIT (git) holds the pinned driver"
    echo "  head       : ${HEAD_COMMIT:-?} (recorded, not compared)"
    case "$DRIVER_COMMIT" in
        "$DECLARED_COMMIT"*) ;;
        *)
            echo "  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
            echo "  NOTE       : the PINNED expectation $DECLARED_COMMIT is not the commit"
            echo "               that holds the driver: it is $DRIVER_COMMIT"
            echo "               NOT FATAL -- the blob at that commit hashes to the pinned"
            echo "               driver sha256 above, so the identity is already proven."
            echo "               The run carries on; HEAD ($HEAD_COMMIT) is recorded only."
            echo "  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
            ;;
    esac
    export GIT_AVAILABLE DECLARED_COMMIT DRIVER_COMMIT HEAD_COMMIT
    return 0
}

# =============================================================================
# GATE 4 -- the checkout agrees with the pin.  The box is read back out of
# run_pulse.py and held FIELD BY FIELD to the pinned values (an exact key set:
# an added or removed field is a different box), its own dt gate is RUN, and
# the verifier's constants are held to the pin as well.
# =============================================================================
gate_checkout() {
    PIN_PY - <<'PYCFG'
import importlib.util
import math
import os
import sys

env = os.environ
repo = env["REPO"]
bad = []


def load(name, rel):
    path = os.path.join(repo, rel)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def need(ok, text):
    if not ok:
        bad.append(text)
        print("  checkout   : FAIL %s" % text)


driver = load("_c6_medium_driver", env["DRIVER"])
verifier = load("_c6_medium_verifier", env["VERIFIER"])

PIN = {
    "variant": env["P_VARIANT"],
    "cell": float(env["P_CELL"]),
    "dt": float(env["P_DT"]),
    "eps_r": float(env["P_EPS_R"]),
    "n_sub": int(env["P_NSUB"]),
    "n_pml": int(env["P_NPML"]),
    "n_strip": int(env["P_NSTRIP"]),
    "n_clean": int(env["P_NCLEAN"]),
    "n_ref": int(env["P_NREF"]),
    "n_air": int(env["P_NAIR"]),
    "n_top": int(env["P_NTOP"]),
    "n_line": int(env["P_NLINE"]),
    "nx": int(env["P_NX"]),
    "ny": int(env["P_NY"]),
    "nz": int(env["P_NZ"]),
    "ix_port": int(env["P_IXPORT"]),
    "k_strip": int(env["P_KSTRIP"]),
    "j_centre": int(env["P_JCENTRE"]),
    "y_half": float(env["P_YHALF"]),
    "x_first": int(env["P_XFIRST"]),
    "x_last": int(env["P_XLAST"]),
    "n_stations": int(env["P_NSTATIONS"]),
    "stations": tuple(int(s) for s in env["P_STATIONS"].split(",")),
    "warm": int(env["P_WARM"]),
    "acc": int(env["P_ACC"]),
}

box = driver.VARIANT_BOXES.get(env["P_VARIANT"])
if box is None:
    print("  checkout   : FAIL VARIANT_BOXES has no %r" % env["P_VARIANT"])
    sys.exit(1)

missing = sorted(set(PIN) - set(box))
extra = sorted(set(box) - set(PIN))
need(not missing and not extra,
     "the box's key set moved: missing %r, unexpected %r (the pin is %d keys)"
     % (missing, extra, len(PIN)))

for key in sorted(set(PIN) & set(box)):
    want, got = PIN[key], box[key]
    if isinstance(want, float):
        ok = abs(float(got) - want) <= 1e-12 * abs(want)
        shown = "%.17e vs pinned %.17e" % (float(got), want)
    else:
        ok = got == want
        shown = "%r vs pinned %r" % (got, want)
    need(ok, "box[%r] = %s" % (key, shown))

try:
    got_dt = driver.check_variant_dt(dict(box))
except ValueError as exc:
    print("  checkout   : FAIL check_variant_dt refused the box: %s" % exc)
    bad.append("check_variant_dt")
else:
    need(abs(float(got_dt) - float(env["P_DT"])) <= 1e-12 * float(env["P_DT"]),
         "check_variant_dt returned %.17e" % float(got_dt))

V = {
    "LOCKED_PLAN_SHA256": env["PREREG_SHA"],
    "MEDIUM_NPZ_PATH": env["NPZ_REL"],
    "CELL": float(env["P_CELL"]),
    "DT": float(env["P_DT"]),
    "NSTEPS_EXPECTED": int(env["NSTEPS"]),
    "N_SUB": int(env["P_NSUB"]),
    "N_PML": int(env["P_NPML"]),
    "N_STRIP": int(env["P_NSTRIP"]),
    "N_CLEAN": int(env["P_NCLEAN"]),
    "N_REF": int(env["P_NREF"]),
    "N_AIR": int(env["P_NAIR"]),
    "N_LINE": int(env["P_NLINE"]),
    "NX": int(env["P_NX"]),
    "NY": int(env["P_NY"]),
    "NZ": int(env["P_NZ"]),
    "IX_PORT": int(env["P_IXPORT"]),
    "K_STRIP": int(env["P_KSTRIP"]),
    "J_CENTRE": int(env["P_JCENTRE"]),
    "Y_HALF": float(env["P_YHALF"]),
    "X_FIRST": int(env["P_XFIRST"]),
    "X_LAST": int(env["P_XLAST"]),
    "N_STATIONS_STUDY": int(env["P_NSTATIONS"]),
    "CAPTURE_CELLS": tuple(int(s) for s in env["P_STATIONS"].split(",")),
    "DURATION": float(env["P_DURATION"]),
    "SPAN_M": float(env["P_SPAN"]),
    "EXPECTED_F0": float(env["P_F0"]),
    "ARM": env["ARM"],
    "COARSE_NPZ_PATH": env["P_COARSE_NPZ"],
}
for name, want in sorted(V.items()):
    got = getattr(verifier, name, None)
    if isinstance(want, float):
        ok = isinstance(got, float) and abs(got - want) <= 1e-12 * abs(want)
        shown = "%r vs pinned %.17e" % (got, want)
    else:
        ok = got == want
        shown = "%r vs pinned %r" % (got, want)
    need(ok, "verifier.%s = %s" % (name, shown))
need(getattr(verifier, "COARSE_NPZ_PATH", None) != env["NPZ_REL"],
     "the verifier's baseline is the same path as this record")

if bad:
    print("  checkout   : %d statement(s) do NOT agree with the pin" % len(bad))
    sys.exit(1)
print("  checkout   : OK (%d box fields, check_variant_dt, %d verifier"
      " constants)" % (len(PIN), len(V)))
sys.exit(0)
PYCFG
}

# =============================================================================
# GATE 5 -- the COMPILED kernel.  The pure-python reference is not authorised at
# this size, so the engine probe (emfit/evolve.py:328 engine_report()) must
# report 'cpp', and the shared object that provided it is hashed into the
# manifest.
# =============================================================================
gate_kernel() {
    KERNEL_LINE="$("$PY" - <<'PYKERNEL' 2>&1
import hashlib
import sys

import emfit.evolve as evolve
import emfit_core

report = evolve.engine_report()
path = getattr(emfit_core, "__file__", "") or ""
try:
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
except OSError as exc:
    digest = "unreadable:%s" % exc
print("\t".join([
    str(report.get("step_engine", "")),
    str(report.get("kernel_abi", "")),
    str(report.get("kernel_name", "")),
    path,
    digest,
]))
PYKERNEL
)"
    KERNEL_RC=$?
    if [ "$KERNEL_RC" -ne 0 ]; then
        echo "  kernel     : the engine probe FAILED (exit $KERNEL_RC):"
        echo "$KERNEL_LINE" | sed 's/^/               /'
        echo "               the solve needs the COMPILED kernel; the"
        echo "               pure-python reference is NOT authorised"
        return 1
    fi
    IFS=$'\t' read -r STEP_ENGINE KERNEL_ABI KERNEL_NAME KERNEL_SO KERNEL_SHA \
        <<<"$KERNEL_LINE"
    if [ "$STEP_ENGINE" != "cpp" ]; then
        echo "  kernel     : step_engine '$STEP_ENGINE', not 'cpp'"
        return 1
    fi
    if [ -z "$KERNEL_SHA" ] || [ "${KERNEL_SHA#unreadable}" != "$KERNEL_SHA" ]; then
        echo "  kernel     : cannot hash the shared object: $KERNEL_SHA"
        return 1
    fi
    echo "  kernel     : $KERNEL_NAME (abi $KERNEL_ABI, step_engine $STEP_ENGINE)"
    echo "  kernel so  : $(_rel "$KERNEL_SO") sha256 $KERNEL_SHA"
    return 0
}

# =============================================================================
# GATE 6 -- one instance only.
# =============================================================================
gate_lock() {
    if ! flock -n "$LOCK_FD"; then
        echo "  lock       : another invocation holds $OUTDIR/.lock"
        return 1
    fi
    echo "  lock       : $OUTDIR/.lock held by this process"
    return 0
}

# =============================================================================
# GATE 7 -- the record must not already be there, and a record that IS there
# must be a COMPLETE, VERIFIED one.  Nothing in this script ever overwrites or
# moves a capture: a completed record is evidence.
#
# THE NPZ IS THE RECORD.  Without it there is no record, whatever else is lying
# in the evidence directory: an attempt that was OOM-killed 40 s in (solve exit
# 137) leaves its declaring manifest and its run.log behind and writes no npz,
# and that debris must not cost a manual archive before every retry.  So the two
# states are told apart by the npz:
#   npz PRESENT -> exactly the behaviour above: the record is classified and the
#                  run exits 0 or 7.  Nothing is moved.
#   npz ABSENT  -> what is there is archivable debris, not a record.  This
#                  function only REPORTS it (return 3, moving nothing, so that
#                  --check can call it read-only); the caller hands the list to
#                  archive_leftovers(), which MOVES it into
#                  $EVID/attempts/attempt_<UTCSTAMP>/ -- never copies, never
#                  deletes -- and the run then proceeds as if the directory had
#                  been empty.
# =============================================================================
gate_record() {
    RECORD_FOUND="absent"
    HAVE_NPZ=0
    HAVE_MANIFEST=0
    if [ -f "$NPZ" ]; then HAVE_NPZ=1; fi
    if [ -f "$MANIFEST" ]; then HAVE_MANIFEST=1; fi

    # --- THE DELETED-RECORD ALARM, and it comes before anything can be
    # archived: the manifest is the witness that a VERIFIED record existed (its
    # state is only settled to $RECORD_DONE after the verifier passed on the
    # npz), so DONE with no npz means the record was DELETED -- REFUSE, never
    # archive the alarm away.
    if [ "$HAVE_NPZ" -eq 0 ] && [ "$HAVE_MANIFEST" -eq 1 ]; then
        MAN_STATE_GUARD="$("$PY" -c 'import json,sys
try:
    with open(sys.argv[1]) as handle:
        man = json.load(handle)
except Exception:
    man = None
print(man.get("record_state") if isinstance(man, dict) else "")' "$MANIFEST" 2>/dev/null)"
        if [ "$MAN_STATE_GUARD" = "$RECORD_DONE" ]; then
            RECORD_FOUND="record_state $MAN_STATE_GUARD but the npz is ABSENT: the record was DELETED"
            echo "  record     : REFUSED -- $RECORD_FOUND (expected npz: $NPZ)"
            return 1
        fi
    fi
    unset MAN_STATE_GUARD

    # --- outcome 0: NO NPZ, so this directory holds no record at all, and
    # whatever else is in it is the debris of an attempt that did not complete.
    # It is REPORTED here and MOVED aside by archive_leftovers().  This function
    # stays read-only: it moves, creates and deletes nothing (--check calls it).
    RECORD_LEFTOVERS=()
    if [ "$HAVE_NPZ" -eq 0 ] && [ -d "$EVID" ]; then
        for _lf in "$EVID"/* "$EVID"/.[!.]* "$EVID"/..?*; do
            if [ ! -e "$_lf" ] && [ ! -L "$_lf" ]; then
                continue
            fi
            if [ "$_lf" = "$EVID/attempts" ]; then
                continue
            fi
            RECORD_LEFTOVERS+=("$_lf")
        done
        unset _lf
        if [ "${#RECORD_LEFTOVERS[@]}" -gt 0 ]; then
            RECORD_FOUND="npz absent; ${#RECORD_LEFTOVERS[@]} leftover item(s) of an attempt that did not complete"
            echo "  record     : NO RECORD -- $RECORD_FOUND"
            for _lf in "${RECORD_LEFTOVERS[@]}"; do
                echo "               leftover : $_lf"
            done
            unset _lf
            echo "               the record IS the npz and it is absent, so none of"
            echo "               this is a completed record.  A real run MOVES it"
            echo "               into $EVID/attempts/attempt_<UTCSTAMP>/ and then"
            echo "               proceeds; nothing is ever deleted."
            return 3
        fi
    fi

    # --- outcome 1: nothing here (and nothing was left behind).  Nothing is
    # created, moved, overwritten or deleted.
    if [ "$HAVE_NPZ" -eq 0 ] && [ "$HAVE_MANIFEST" -eq 0 ]; then
        echo "  record     : absent -- no npz and no manifest (this run would"
        echo "               create both)"
        echo "               npz      : $NPZ (absent)"
        echo "               manifest : $MANIFEST (absent)"
        return 0
    fi

    # --- an npz with NO manifest is its own state: unverifiable, so REFUSED.
    if [ "$HAVE_MANIFEST" -eq 0 ]; then
        RECORD_FOUND="npz present, manifest ABSENT"
        echo "  record     : REFUSED -- $RECORD_FOUND"
        echo "               an npz with no manifest cannot be verified, and this"
        echo "               script never invents a manifest for a capture it did"
        echo "               not declare; nothing was touched"
        echo "               npz      : $NPZ (present)"
        return 1
    fi

    # --- a manifest IS here (it is the declaration): read its record_state.
    MAN_FIELDS="$("$PY" -c 'import json,sys
try:
    with open(sys.argv[1]) as handle:
        man = json.load(handle)
except Exception:
    man = None
if not isinstance(man, dict):
    print("?\t?\t?")
else:
    def field(key):
        value = man.get(key)
        return "?" if value is None else str(value)
    print("\t".join([field("record_state"), field("exit_code"),
                     field("verify_exit_code")]))' "$MANIFEST" 2>/dev/null)"
    IFS=$'\t' read -r MAN_STATE MAN_EXIT MAN_VERIFY <<<"$MAN_FIELDS"

    if [ "$MAN_STATE" = "$RECORD_FAILED_SOLVE" ] \
            || [ "$MAN_STATE" = "$RECORD_FAILED_VERIFY" ]; then
        RECORD_FOUND="record_state $MAN_STATE (solve exit ${MAN_EXIT:-?}, verifier exit ${MAN_VERIFY:-?})"
        echo "  record     : REFUSED -- $RECORD_FOUND"
        echo "               the manifest says this run FAILED: nothing here is a"
        echo "               completed record; nothing was touched"
        return 1
    fi
    if [ "$MAN_STATE" = "$RECORD_PENDING" ]; then
        RECORD_FOUND="declared, solve pending (record_state $MAN_STATE, exit_code ${MAN_EXIT:-?})"
        echo "  record     : REFUSED -- $RECORD_FOUND"
        echo "               a run was started and did not complete: the manifest"
        echo "               declares the run and no verified record exists"
        echo "               npz      : $([ "$HAVE_NPZ" -eq 1 ] && echo present || echo absent)"
        return 1
    fi
    if [ "$HAVE_NPZ" -eq 0 ]; then
        RECORD_FOUND="manifest present (record_state ${MAN_STATE:-empty}), npz ABSENT"
        echo "  record     : REFUSED -- declared, solve pending: a run was started"
        echo "               and did not complete ($RECORD_FOUND)"
        echo "               manifest : $MANIFEST (present)"
        return 1
    fi
    if [ "$MAN_STATE" = "$RECORD_DONE" ]; then
        if [ "$MAN_EXIT" != "0" ] || [ "$MAN_VERIFY" != "0" ]; then
            RECORD_FOUND="record_state $MAN_STATE but exit_code ${MAN_EXIT:-?} and verify_exit_code ${MAN_VERIFY:-?}"
            echo "  record     : REFUSED -- $RECORD_FOUND: not a completed record"
            return 1
        fi
        "$PY" "$REPO/$VERIFIER" --npz "$NPZ" --manifest "$MANIFEST" \
            > /dev/null 2>&1
        VERIFY_RC=$?
        if [ "$VERIFY_RC" -ne 0 ]; then
            RECORD_FOUND="record_state $MAN_STATE, exit_code 0, but the verifier exited $VERIFY_RC"
            echo "  record     : REFUSED -- $RECORD_FOUND"
            return 1
        fi
        RECORD_FOUND="record_state $MAN_STATE, exit_code 0, verifier exit 0"
        echo "  record     : COMPLETE and VERIFIED ($RECORD_FOUND)"
        echo "               npz sha256 $(_sha256 "$NPZ")"
        return 2
    fi
    RECORD_FOUND="unclassifiable record_state '$MAN_STATE'"
    echo "  record     : REFUSED -- unclassifiable: the manifest's record_state"
    echo "               is '${MAN_STATE}' (exit_code ${MAN_EXIT:-?}, verifier"
    echo "               ${MAN_VERIFY:-?}); the known states are $RECORD_PENDING,"
    echo "               $RECORD_DONE, $RECORD_FAILED_SOLVE, $RECORD_FAILED_VERIFY"
    return 1
}

# =============================================================================
# ARCHIVE THE DEBRIS OF AN ATTEMPT THAT DID NOT COMPLETE -- called only for
# gate 7's outcome 3 (npz absent, evidence directory not empty).  Every item
# directly in the evidence directory, except attempts/ itself (that is where
# they go), is MOVED into attempts/attempt_<UTCSTAMP>/: never copied, never
# deleted, so the history of the failed attempts survives beside the record and
# the directory the run writes into is empty again.  A failure returns 1 and the
# CALLER exits 7 -- a run must never start over debris it could not preserve.
# =============================================================================
archive_leftovers() {
    if [ "${#RECORD_LEFTOVERS[@]}" -eq 0 ]; then
        return 0
    fi
    ARCHIVE_STAMP="$(date -u +%Y-%m-%dT%H%M%SZ)"
    ARCHIVE_DIR="$EVID/attempts/attempt_$ARCHIVE_STAMP"
    _banner
    echo "ARCHIVING THE LEFTOVERS OF AN ATTEMPT THAT DID NOT COMPLETE"
    echo "  why        : the npz is absent, so no completed record exists here"
    echo "  source     : $EVID"
    echo "  archive    : $ARCHIVE_DIR"
    echo "  items      : ${#RECORD_LEFTOVERS[@]} (moved, not copied, not deleted)"
    _banner
    if ! mkdir -p "$EVID/attempts"; then
        echo "run_medium: cannot create $EVID/attempts" >&2
        return 1
    fi
    # mkdir without -p on the leaf: an attempt stamp that already exists is a
    # failure, never a merge into somebody else's archive.
    if ! mkdir "$ARCHIVE_DIR"; then
        echo "run_medium: cannot create the archive directory $ARCHIVE_DIR" >&2
        return 1
    fi
    for _lf in "${RECORD_LEFTOVERS[@]}"; do
        if ! mv -- "$_lf" "$ARCHIVE_DIR/"; then
            echo "run_medium: cannot move $_lf into $ARCHIVE_DIR" >&2
            echo "run_medium: NOTHING WAS DELETED -- what already reached the" >&2
            echo "run_medium: archive stays there, and the run stops here." >&2
            unset _lf
            return 1
        fi
        echo "  moved      : $_lf"
        echo "               -> $ARCHIVE_DIR/${_lf##*/}"
    done
    unset _lf
    RECORD_FOUND="absent -- ${#RECORD_LEFTOVERS[@]} leftover item(s) archived to $ARCHIVE_DIR"
    echo "  archived   : $ARCHIVE_DIR"
    echo "  the run proceeds as if $EVID had been empty."
    return 0
}

# --- the pin, exported for the gate helpers --------------------------------
export REPO PREREG PREREG_SHA NSTEPS DRIVER DRIVER_SHA VERIFIER VARIANT ARM
export RUN_ID THREADS OUTDIR EVID LOGDIR LOG NPZ NPZ_NAME MANIFEST PY
export P_VARIANT P_CELL P_DT P_EPS_R P_NSUB P_NPML P_NSTRIP P_NCLEAN P_NREF
export P_NAIR P_NTOP P_NLINE P_NX P_NY P_NZ P_IXPORT P_KSTRIP P_JCENTRE
export P_YHALF P_XFIRST P_XLAST P_NSTATIONS P_STATIONS P_WARM P_ACC P_SPAN
export P_DURATION P_F0 P_COARSE_NPZ
export NPZ_REL OUTDIR_REL

NPZ_REL="$(_rel "$NPZ")"
OUTDIR_REL="$(_rel "$OUTDIR")"
VERIFIER_MEDIUM_NPZ_PATH="$("$PY" - <<'PYNPZ'
import importlib.util
import os
import sys

path = os.path.join(os.environ["REPO"], os.environ["VERIFIER"])
spec = importlib.util.spec_from_file_location("_c6_medium_npz", path)
module = importlib.util.module_from_spec(spec)
sys.modules["_c6_medium_npz"] = module
spec.loader.exec_module(module)
print(module.MEDIUM_NPZ_PATH)
PYNPZ
)"
export VERIFIER_MEDIUM_NPZ_PATH

DRIVER_OUT_DIR="$("$PY" - <<'PYOUT'
import importlib.util
import os
import sys

path = os.path.join(os.environ["REPO"], os.environ["DRIVER"])
spec = importlib.util.spec_from_file_location("_c6_medium_out", path)
module = importlib.util.module_from_spec(spec)
sys.modules["_c6_medium_out"] = module
spec.loader.exec_module(module)
print(module.OUT_DIR)
PYOUT
)"
export DRIVER_OUT_DIR

# `PIN_PY` runs a heredoc with the gate's stdin, so the helpers below read the
# script text from stdin exactly once (a function cannot consume the heredoc).
PIN_PY() { "$PY" "$@"; }

# The python and the BLAS caps the solve needs, seen once and recorded.
SITE="$REPO/.venv/lib/python3.12/site-packages"
if [ -d "$SITE" ]; then
    PYTHONPATH="$SITE:$REPO/build/cpp:$REPO"
else
    PYTHONPATH="$REPO/build/cpp:$REPO"
fi
export PYTHONPATH
PY_VERSION="$("$PY" -V 2>&1)"
NUMPY_VERSION="$("$PY" -c 'import numpy; print(numpy.__version__)' 2>&1 || true)"
MY_HOSTNAME="$(hostname 2>/dev/null || echo '?')"
NPROC="$(nproc 2>/dev/null || echo '?')"
# The free memory at pre-flight, recorded next to the core count.  A twin of
# this run, at 2x this work, was killed mid-solve with exit -9 (SIGKILL: the
# OOM killer), so the memory that is left is part of what this run is being
# authorised against.
MEM_AVAILABLE_KB="$(awk '/^MemAvailable:/ {print $2; exit}' /proc/meminfo 2>/dev/null)"
case "${MEM_AVAILABLE_KB:-}" in
    ''|*[!0-9]*) MEM_AVAILABLE_KB="" ;;
esac
if [ -n "$MEM_AVAILABLE_KB" ]; then
    MEM_AVAILABLE_HUM="$(awk -v k="$MEM_AVAILABLE_KB" 'BEGIN {printf "%.2f GiB", k / 1048576}')"
else
    MEM_AVAILABLE_HUM="unknown (no MemAvailable in /proc/meminfo)"
fi
KERNEL_ABI=""
KERNEL_NAME=""
KERNEL_SO=""
KERNEL_SHA=""
DRIVER_COMMIT=""
HEAD_COMMIT=""
GOT_PREREG_SHA=""
GOT_DRIVER_SHA=""

PRIO=()
if [ "${NICE:-1}" != "0" ]; then
    if command -v ionice >/dev/null 2>&1 && command -v nice >/dev/null 2>&1; then
        PRIO=(ionice -c3 nice -n 19)
    elif command -v nice >/dev/null 2>&1; then
        PRIO=(nice -n 19)
    fi
fi
if [ "${#PRIO[@]}" -gt 0 ]; then PRIO_TXT="${PRIO[*]}"; else PRIO_TXT="none"; fi

# =============================================================================
# THE MANIFEST IS WRITTEN BEFORE THE SOLVE, so the record can never outrun it.
# write_manifest() and every variable it reads are established HERE -- before
# the gates and before the preflight -- so the manifest can be written BEFORE
# the driver is launched, and nothing it builds can fail on a variable that is
# not set yet (set -u makes that fatal) or on an empty value (every empty value
# is emitted as JSON null).
#
# WHY: the driver writes the record in ONE np.savez (run_pulse.py:2470) and this
# wrapper wrote the manifest after it.  A wrapper dying in that gap -- or a
# manifest write that raised -- left a COMPLETE npz with no manifest, and this
# run is authorised exactly once.  Declaring the run first closes the gap: an
# npz whose manifest still says declared_solve_pending is a state gate 7 REFUSES
# and reports, which is recoverable, instead of an unverifiable record.
# =============================================================================
# --- ARGV: the historic command, plus this run's own identity ---------------
ARGV=(--arm "$ARM" --variant "$VARIANT" --capture-signals --nsteps "$NSTEPS"
      --threads "$THREADS" --out "$OUTDIR")

# Every value write_manifest() reads, empty until the run has produced it.
NPZ_BYTES=""
NPZ_SHA=""
LOG_BYTES=""
LOG_SHA=""
END_UTC=""
WALL_SECONDS=""
EXIT_CODE=""
VERIFY_EXIT=""
VERIFY_STDOUT_SHA=""
START_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
START_EPOCH="$(date -u +%s)"
VERIFY_STDOUT="$EVID/verify_stdout.txt"
VERIFY_STDOUT_REL="$(_rel "$VERIFY_STDOUT")"
LOG_REL="$(_rel "$LOG")"
ARGV_JSON="$("$PY" -c 'import json,sys; print(json.dumps(sys.argv[1:]))' "${ARGV[@]}")"
RECORD_FOUND=""
RECORD_STATE="$RECORD_PENDING"
RECORD_NOTE="this manifest DECLARES the run and is written before the driver starts: no record exists yet (record_state $RECORD_PENDING)"

# EVERY name write_manifest() reads through os.environ must appear here (or
# above): an unexported name is silently invisible to the python, so a value
# the run really produced would reach the manifest as null and the record
# would settle in a state nothing can undo.  VERIFY_EXIT and KERNEL_SO were
# both in that hole; they are exported here.
export RUN_ID VARIANT ARM THREADS PREREG PREREG_SHA DRIVER VERIFIER \
       PY_VERSION NUMPY_VERSION MY_HOSTNAME NPROC MEM_AVAILABLE_KB \
       START_UTC END_UTC \
       WALL_SECONDS EXIT_CODE VERIFY_EXIT NPZ_BYTES NPZ_SHA LOG_BYTES LOG_SHA \
       ARGV_JSON OUTDIR_REL NPZ_REL LOG_REL DRIVER_COMMIT HEAD_COMMIT \
       KERNEL_NAME KERNEL_SO KERNEL_ABI KERNEL_SHA GIT_AVAILABLE \
       DECLARED_COMMIT \
       RECORD_STATE RECORD_NOTE RECORD_FOUND VERIFY_STDOUT \
       VERIFY_STDOUT_REL VERIFY_STDOUT_SHA
export NSTEPS P_CELL P_DT P_NSUB P_NPML P_NSTRIP P_NCLEAN P_NREF P_NAIR
export P_NLINE P_NX P_NY P_NZ P_IXPORT P_KSTRIP P_JCENTRE P_XFIRST P_XLAST
export P_NSTATIONS P_STATIONS P_SPAN P_DURATION P_F0 P_COARSE_NPZ

write_manifest() {
    "$PY" - "$MANIFEST" <<'PYMANIFEST'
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


def _rel(name):
    return env.get(name) or None


def _str(name):
    """An empty value is an ABSENT value: JSON null, never a bare ""."""
    return env.get(name) or None


specification = {
    "plan": env["PREREG"],
    "preregistration_sha256": env["PREREG_SHA"],
    "plan_sections": "3 (K = 12 row), 5 (stations), 6 (one analysis bin), 8",
    "variant": env["VARIANT"],
    "arm": env["ARM"],
    "nsteps": int(env["NSTEPS"]),
    "n_acc": int(env["NSTEPS"]),
    "n_warm": 0,
    "cell": float(env["P_CELL"]),
    "dt": float(env["P_DT"]),
    "n_sub": int(env["P_NSUB"]),
    "n_pml": int(env["P_NPML"]),
    "n_strip": int(env["P_NSTRIP"]),
    "n_clean": int(env["P_NCLEAN"]),
    "n_ref": int(env["P_NREF"]),
    "n_air": int(env["P_NAIR"]),
    "n_line": int(env["P_NLINE"]),
    "nx": int(env["P_NX"]),
    "ny": int(env["P_NY"]),
    "nz": int(env["P_NZ"]),
    "ix_port": int(env["P_IXPORT"]),
    "k_strip": int(env["P_KSTRIP"]),
    "j_centre": int(env["P_JCENTRE"]),
    "x_first": int(env["P_XFIRST"]),
    "x_last": int(env["P_XLAST"]),
    "n_stations": int(env["P_NSTATIONS"]),
    "stations": [int(s) for s in env["P_STATIONS"].split(",")],
    "span_m": float(env["P_SPAN"]),
    "duration": float(env["P_DURATION"]),
    "study_f0": float(env["P_F0"]),
    "coarse_npz_path": env["P_COARSE_NPZ"],
}

implementation = {
    "driver": env["DRIVER"],
    "driver_file_sha256": env["DRIVER_SHA"],
    "driver_commit": _str("DRIVER_COMMIT"),
    "head_commit": _str("HEAD_COMMIT"),
    "declared_commit": env["DECLARED_COMMIT"],
    "git_available": env["GIT_AVAILABLE"] == "true",
    "kernel_name": _str("KERNEL_NAME"),
    "kernel_abi": _int("KERNEL_ABI"),
    "kernel_shared_object": _rel("KERNEL_SO"),
    "kernel_shared_object_sha256": _str("KERNEL_SHA"),
    "argv": json.loads(env["ARGV_JSON"]),
    "threads": _int("THREADS"),
    "verifier": env["VERIFIER"],
    "manifest_writer": env["RUN_ID"],
}

environment = {
    "python_version": env["PY_VERSION"],
    "numpy_version": env["NUMPY_VERSION"],
    "hostname": env["MY_HOSTNAME"],
    "nproc": _int("NPROC"),
    "mem_available_kb": _int("MEM_AVAILABLE_KB"),
    "outdir": env["OUTDIR_REL"],
    "log_path": env["LOG_REL"],
    "log_bytes": _int("LOG_BYTES"),
    "log_sha256": env.get("LOG_SHA") or None,
    "start_utc": _str("START_UTC"),
    "end_utc": _str("END_UTC"),
    "wall_seconds": _int("WALL_SECONDS"),
    "solve_exit_code": _int("EXIT_CODE"),
    "verify_exit_code": _int("VERIFY_EXIT"),
    "verify_stdout_path": _str("VERIFY_STDOUT_REL"),
    "verify_stdout_sha256": env.get("VERIFY_STDOUT_SHA") or None,
}

manifest = {
    "run_id": env["RUN_ID"],
    "variant": env["VARIANT"],
    "arm": env["ARM"],
    "npz_path": env["NPZ_REL"],
    "npz_bytes": _int("NPZ_BYTES"),
    "npz_sha256": env.get("NPZ_SHA") or None,
    "exit_code": _int("EXIT_CODE"),
    "verify_exit_code": _int("VERIFY_EXIT"),
    "record_state": _str("RECORD_STATE"),
    "record_state_note": _str("RECORD_NOTE"),
    "specification": specification,
    "implementation": implementation,
    "environment": environment,
    "other_top_level_keys": "specification and implementation are the two"
                            " blocks the verifier reads; environment is the"
                            " third and is not one of them",
}

with open(sys.argv[1], "w") as handle:
    json.dump(manifest, handle, indent=2, sort_keys=True)
    handle.write("\n")
print("manifest: %s (%d top-level keys)" % (sys.argv[1], len(manifest)))
PYMANIFEST
}

# =============================================================================
# --check: every gate, read-only.  No directory is created, no lock is taken,
# no solve, no npz, no manifest.
# =============================================================================
FAILED=0
if [ "$CHECK_ONLY" -eq 1 ]; then
    _banner
    echo "CHECK ONLY  $RUN_ID -- no directory, lock, solve, npz or manifest"
    _banner
    echo "  repo       : $REPO"
    echo "  python     : $PY -> $PY_VERSION"
    echo "  numpy      : $NUMPY_VERSION"
    echo "  hostname   : $MY_HOSTNAME"
    echo "  nproc      : $NPROC"
    echo "  threads    : $THREADS (OMP/MKL/OPENBLAS/NUMEXPR)"
    echo "  priority   : $PRIO_TXT"
    echo "  PYTHONPATH : $PYTHONPATH"
    echo ""
    echo "gate 1  the pre-registration is the locked document"
    gate_prereg || { echo "  RESULT 1: FAIL"; FAILED=1; }
    [ "$FAILED" -eq 0 ] && echo "  RESULT 1: PASS"
    echo ""
    echo "gate 2  the pinned spec is self-consistent"
    gate_pin || { echo "  RESULT 2: FAIL"; FAILED=1; }
    [ "$FAILED" -eq 0 ] && echo "  RESULT 2: PASS"
    echo ""
    echo "gate 3  the driver is the pinned file"
    gate_driver || { echo "  RESULT 3: FAIL"; FAILED=1; }
    [ "$FAILED" -eq 0 ] && echo "  RESULT 3: PASS"
    echo ""
    echo "gate 4  the checkout agrees with the pin"
    gate_checkout || { echo "  RESULT 4: FAIL"; FAILED=1; }
    [ "$FAILED" -eq 0 ] && echo "  RESULT 4: PASS"
    echo ""
    echo "gate 5  the compiled kernel"
    gate_kernel || { echo "  RESULT 5: FAIL"; FAILED=1; }
    [ "$FAILED" -eq 0 ] && echo "  RESULT 5: PASS"
    echo ""
    echo "gate 6  one instance only"
    echo "  lock       : NOT TAKEN (--check is read-only; a real run takes"
    echo "               $OUTDIR/.lock with flock -n)"
    echo "  RESULT 6: SKIP (read-only)"
    echo ""
    echo "gate 7  the record is not already there"
    gate_record
    REC_RC=$?
    if [ "$REC_RC" -eq 0 ]; then
        echo "  RESULT 7: PASS (informational -- nothing is written by --check)"
    elif [ "$REC_RC" -eq 2 ]; then
        echo "  RESULT 7: the run is ALREADY COMPLETE (a real run exits 0):"
        echo "            $RECORD_FOUND"
    elif [ "$REC_RC" -eq 3 ]; then
        echo "  RESULT 7: PASS -- a real run would first ARCHIVE the leftovers of"
        echo "            an attempt that did not complete, then proceed.  --check"
        echo "            moves nothing:"
        echo "            $RECORD_FOUND"
    else
        echo "  RESULT 7: a real run would REFUSE (exit 7) and touch nothing:"
        echo "            found $RECORD_FOUND"
    fi
    echo ""
    _banner
    echo "the exact command that would run:"
    echo "  cd $REPO && $PY -u $DRIVER --arm $ARM --variant $VARIANT \\"
    echo "      --capture-signals --nsteps $NSTEPS --threads $THREADS \\"
    echo "      --out $OUTDIR"
    echo ""
    echo "derived facts:"
    echo "  cells                   : $P_NX * $P_NY * $P_NZ = $((P_NX * P_NY * P_NZ))"
    echo "  cell-steps              : $((P_NX * P_NY * P_NZ * NSTEPS))"
    echo "  expected dt             : $P_DT s (check_variant_dt: CFL and DT_FROZEN/2)"
    echo "  expected duration       : $P_DURATION s (nsteps * dt)"
    echo "  expected study_f0       : $P_F0 Hz (10 / (nsteps * dt))"
    echo "  station window          : $P_SPAN m ($P_XFIRST .. $P_XLAST)"
    echo "  npz would be            : $NPZ"
    echo "  manifest would be       : $MANIFEST"
    echo "  evidence would be       : $EVID (manifest.json, run.log, verify_stdout.txt)"
    echo "  log would be            : $LOG"
    echo "  cost                    : ~4900 s (~82 min) at $THREADS threads"
    echo "                            from 16.0x the coarse rung's cell-steps"
    echo "                            (308 s, 3375 steps); 24323 s (6 h 45 m)"
    echo "                            precedent exists, and OOM is a hazard"
    _banner
    if [ "$FAILED" -ne 0 ]; then
        echo "CHECK FAILED: at least one gate above did not pass."
        exit 1
    fi
    echo "CHECK PASSED: the gates pass; nothing was run."
    exit 0
fi

# =============================================================================
# THE RUN.  Every gate, in order, stopping at the first failure.
# =============================================================================
_banner
echo "PREFLIGHT  $RUN_ID"
echo "  repo       : $REPO"
echo "  python     : $PY -> $PY_VERSION"
echo "  numpy      : $NUMPY_VERSION"
echo "  hostname   : $MY_HOSTNAME"
echo "  nproc      : $NPROC"
echo "  mem avail  : $MEM_AVAILABLE_HUM (MemAvailable, /proc/meminfo)"
echo "  threads    : $THREADS (OMP/MKL/OPENBLAS/NUMEXPR)"
echo "  priority   : $PRIO_TXT"
echo "  PYTHONPATH : $PYTHONPATH"

if [ -n "$MEM_AVAILABLE_KB" ] && [ "$MEM_AVAILABLE_KB" -lt 7000000 ]; then
    _warn "WARNING: MEMORY IS SHORT -- MemAvailable is $MEM_AVAILABLE_HUM ($MEM_AVAILABLE_KB kB), below the 7000000 kB (~6.68 GiB) threshold" \
          " WHAT THIS RUN MEASURED: attempt 1 was OOM-killed (solve exit 137) with" \
          " 4384256 kB (4.18 GiB) MemAvailable, attempt 2 with 5034180 kB (4.80" \
          " GiB); attempt 3 solved 3324 s and completed with 7371084 kB (7.03" \
          " GiB).  Both kills happened ABOVE the 4 GiB that used to be the" \
          " threshold, so that warning stayed silent through exactly the kills it" \
          " exists to catch; 7000000 kB sits under the memory the successful" \
          " attempt had, so it fires where the kills happened." \
          " Free memory before leaving this: swap and page cache are not reserves," \
          " and the solve below is multi-hour." \
          " THE RUN IS STILL AUTHORISED: this is a warning only.  It changes no" \
          " exit code and gates nothing; it is printed so the hours that follow" \
          " are entered with the memory in mind."
fi

if ! gate_prereg; then
    _warn "REFUSING TO RUN: THE PRE-REGISTRATION IS NOT THE LOCKED ONE" \
          "  file     : $REPO/$PREREG" \
          "  expected : $PREREG_SHA" \
          " The locked plan is the sole authority for this one run.  If the" \
          " document was edited it must be re-locked and re-reviewed FIRST;" \
          " this script will not take a single step against a changed plan."
    exit 3
fi

if ! gate_pin; then
    _warn "REFUSING TO RUN: THE PINNED SPEC IS NOT SELF-CONSISTENT" \
          " A pinned field contradicts the builder's own rules, so the box" \
          " that would be solved is not the box the plan names.  REPORT it."
    exit 6
fi

if ! gate_driver; then
    _warn "REFUSING TO RUN: THE DRIVER IDENTITY CANNOT BE ESTABLISHED" \
          "  file     : $DRIVER" \
          "  pinned   : $DRIVER_SHA" \
          "  reason   : ${GATE3_REASON:-?}" \
          " The manifest names the commit that produced the record; a commit" \
          " that does not hold this driver makes the record unverifiable."
    exit 8
fi

if ! gate_checkout; then
    _warn "REFUSING TO RUN: THE CHECKOUT DOES NOT AGREE WITH THE PIN" \
          " run_pulse.py's VARIANT_BOXES[k12nc60], its check_variant_dt() and" \
          " verify_c6_medium_record.py's constants are held to the pin.  One" \
          " of them moved: REPORT it, never re-pin this runner to match."
    exit 6
fi

if ! gate_kernel; then
    _warn "REFUSING TO RUN: NO COMPILED KERNEL" \
          " The pure-python reference is NOT authorised for this run." \
          " Nothing ran."
    exit 5
fi

# --- the directories the lock, the log and the evidence need ----------------
for _d in "$OUTDIR" "$EVID" "$LOGDIR"; do
    mkdir -p "$_d" || { echo "run_medium: cannot create $_d" >&2; exit 4; }
done
unset _d

exec {LOCK_FD}>"$OUTDIR/.lock" || {
    echo "run_medium: cannot open $OUTDIR/.lock" >&2
    exit 4
}
if ! gate_lock; then
    echo "nothing was run" >&2
    exit 4
fi

gate_record
REC_RC=$?
if [ "$REC_RC" -eq 2 ]; then
    _banner
    echo "ALREADY COMPLETE: $NPZ"
    echo "  manifest : $MANIFEST (exit_code 0, verifier passes)"
    echo "  sha256   : $(_sha256 "$NPZ")"
    echo "  nothing was run, and nothing was moved: a completed record is"
    echo "  evidence.  A re-run needs a NEW plan, not a --force here."
    _banner
    exit 0
elif [ "$REC_RC" -eq 3 ]; then
    if ! archive_leftovers; then
        _warn "REFUSING TO RUN: THE LEFTOVERS OF THE EARLIER ATTEMPT COULD NOT BE ARCHIVED" \
              "  evidence : $EVID" \
              "  npz      : $NPZ (absent -- there is no completed record here)" \
              "  found    : $RECORD_FOUND" \
              " The debris is still where it was: NOTHING WAS DELETED.  A run" \
              " must not start over leftovers it could not preserve; move them" \
              " by hand and re-run."
        exit 7
    fi
elif [ "$REC_RC" -ne 0 ]; then
    _warn "REFUSING TO RUN: A STALE OR UNACCEPTED RECORD IS PRESENT" \
          "  npz      : $NPZ" \
          "  manifest : $MANIFEST" \
          "  found    : $RECORD_FOUND" \
          " This script never overwrites and never moves a capture.  Decide" \
          " what the existing artefact is FIRST (it is either evidence or it" \
          " is not); nothing was touched."
    exit 7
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

echo ""
echo "watch progress with: tail -f $LOG"
echo "the driver prints one meter line every 200 steps; the npz is written in"
echo "ONE savez at the very end."
echo ""

cd "$REPO" || { echo "run_medium: cannot cd $REPO" >&2; exit 2; }
START_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
START_EPOCH="$(date -u +%s)"

# --- THE LOG CARRIES ITS OWN IDENTITY, BEFORE THE SOLVE STARTS --------------
# The driver's output is APPENDED to this file (tee -a below), so the header
# written here is not destroyed by the pipeline: the run id, the variant, the
# arm, the step and thread counts, the record path, the evidence directory and
# the two load-bearing sha256s are the first lines of the log, ahead of every
# driver line, and the same bytes are copied to $EVID/run.log at the end.  The
# redirect is `>` (not `>>`) so a log left behind by an earlier attempt cannot
# be spliced in front of this run's header.
{
    _banner
    echo "HEADER   $RUN_ID"
    echo "  start    : $START_UTC"
    echo "  run id   : $RUN_ID"
    echo "  variant  : $VARIANT"
    echo "  arm      : $ARM"
    echo "  nsteps   : $NSTEPS"
    echo "  threads  : $THREADS"
    echo "  npz      : $NPZ"
    echo "  evidence : $EVID"
    echo "  plan     : $PREREG sha256 $PREREG_SHA"
    echo "  driver   : $DRIVER sha256 $DRIVER_SHA"
    echo "  command  : $CMD_DISPLAY"
    _banner
} > "$LOG" || { echo "run_medium: cannot write the log header to $LOG" >&2; exit 4; }

# =============================================================================
# DECLARE THE RUN, BEFORE IT IS SOLVED.  record_state is $RECORD_PENDING here,
# so from this point on the record can never exist without the manifest that
# declares it: gate 7 refuses an npz whose manifest still says pending.
# =============================================================================
if ! write_manifest; then
    _warn "REFUSING TO RUN: THE DECLARING MANIFEST COULD NOT BE WRITTEN" \
          "  manifest : $MANIFEST" \
          " A record written without the manifest that declares it cannot be" \
          " verified, and this run is authorised exactly once.  Nothing was run."
    exit 4
fi
"${FULLCMD[@]}" 2>&1 | tee -a "$LOG"
EXIT_CODE=${PIPESTATUS[0]}
END_EPOCH="$(date -u +%s)"
END_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
WALL_SECONDS=$((END_EPOCH - START_EPOCH))
echo ""
echo "solve exit $EXIT_CODE after $WALL_SECONDS s ($START_UTC -> $END_UTC)"

# =============================================================================
# VERIFY -- a run whose record fails verification is NOT a completed run.
# The verifier needs the manifest to exist, and the manifest must record the
# verifier's own exit, so the manifest is written THREE times: BEFORE the solve
# (the declaration, record_state $RECORD_PENDING), once more before the verifier
# runs (verify_exit_code null), and once after (the real code and the settled
# record_state).
# =============================================================================
if [ "$EXIT_CODE" -eq 0 ]; then
    if [ ! -f "$NPZ" ]; then
        echo "run_medium: the driver exited 0 but there is no $NPZ" >&2
        VERIFY_EXIT=99
    else
        echo ""
        echo "verifying the record: $PY $VERIFIER --npz $NPZ --manifest $MANIFEST"
    fi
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

# The manifest is written again here, before the verifier runs, so the verifier
# reads a manifest of THIS record.  record_state is still $RECORD_PENDING: the
# write at the end of this script settles it to $RECORD_DONE, or to a failed
# state, once the verifier's own exit is known.
write_manifest

if [ -z "$VERIFY_EXIT" ] && [ "$EXIT_CODE" -eq 0 ] \
        && [ -n "${NPZ_SHA:-}" ]; then
    "$PY" "$REPO/$VERIFIER" --npz "$NPZ" --manifest "$MANIFEST" \
        > "$VERIFY_STDOUT" 2>&1
    VERIFY_EXIT=$?
    cat "$VERIFY_STDOUT"
    cat "$VERIFY_STDOUT" >> "$LOG"
    VERIFY_STDOUT_SHA="$(_sha256 "$VERIFY_STDOUT")"
    export VERIFY_STDOUT_SHA
    echo ""
    echo "verifier exit $VERIFY_EXIT (its stdout is kept at"
    echo "  $VERIFY_STDOUT and appended to the log)"
fi

# --- the evidence directory is self-contained: its own copy of the log ------
{
    echo ""
    echo "==============================================================="
    echo "FOOTER   $RUN_ID"
    echo "  start    : $START_UTC"
    echo "  end      : $END_UTC"
    echo "  wall     : $WALL_SECONDS s"
    echo "  solve    : exit $EXIT_CODE"
    echo "  verify   : exit ${VERIFY_EXIT:-not run}"
    echo "  npz      : $NPZ ($NPZ_SHA)"
    echo "==============================================================="
} >> "$LOG"
cp "$LOG" "$EVID/run.log" || echo "run_medium: could not copy $LOG to $EVID/run.log" >&2

# =============================================================================
# MEASURE THE LOG LAST.  environment.log_bytes / log_sha256 are the identity a
# reviewer holds the DELIVERED log to, so they are taken HERE, from the log as
# it stands at the final manifest write: every wrapper append is already in it
# (the header, the driver's tee, the verifier's stdout, the footer above),
# $EVID/run.log is a byte copy of exactly these bytes, and NOTHING is appended
# to $LOG after this point.  The two earlier measurements -- before the
# declaring manifest and before the pre-verify one -- stay where they are: those
# manifests legitimately record a log that is still in progress.
# =============================================================================
LOG_BYTES=""
LOG_SHA=""
if [ -f "$LOG" ]; then
    LOG_BYTES="$(wc -c < "$LOG" | tr -d ' ')"
    LOG_SHA="$(_sha256 "$LOG")"
fi

# --- the record's state, settled: DONE needs BOTH exit codes to be 0 -------
if [ "$EXIT_CODE" -ne 0 ]; then
    RECORD_STATE="$RECORD_FAILED_SOLVE"
    RECORD_NOTE="the driver exited $EXIT_CODE: there is no completed record"
elif [ "${VERIFY_EXIT:-99}" != "0" ]; then
    RECORD_STATE="$RECORD_FAILED_VERIFY"
    RECORD_NOTE="the driver exited 0 but the record did not verify: the verifier exited ${VERIFY_EXIT:-99}"
else
    RECORD_STATE="$RECORD_DONE"
    RECORD_NOTE="the driver exited 0 and the verifier exited 0: the record is complete and verified"
fi
write_manifest

_banner
echo "RESULT   $RUN_ID"
echo "  npz      : $NPZ"
echo "  npz bytes: ${NPZ_BYTES:-none}"
echo "  npz sha256: ${NPZ_SHA:-none}"
echo "  log      : $LOG"
echo "  evidence : $EVID (manifest.json, run.log, verify_stdout.txt)"
echo "  exit     : solve ${EXIT_CODE}, verify ${VERIFY_EXIT:-not run}"
_banner

if [ "$EXIT_CODE" -ne 0 ]; then
    echo "NOT A COMPLETED RUN: the solve exited $EXIT_CODE" >&2
    exit "$EXIT_CODE"
fi
if [ "${VERIFY_EXIT:-99}" != "0" ]; then
    echo "NOT A COMPLETED RUN: verify_c6_medium_record.py exited ${VERIFY_EXIT:-99}" >&2
    exit "${VERIFY_EXIT:-1}"
fi
echo "COMPLETE: $RUN_ID -- the record passed every hard check."
exit 0
