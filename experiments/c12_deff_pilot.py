#!/usr/bin/env python3
"""experiments/c12_deff_pilot.py -- design-effect PILOT on fresh draws (PREDECLARED-INPUT PILOT).

WHAT THIS IS.  A pilot that measures the CLUSTERED sampling sd of the C12 model-centred coverage
statistic and its design effect on draws that were never used by the governed evaluation, so that
a later tolerance can quote a deff that is fixed BEFORE the numbers it is applied to are seen.

The coverage/design-effect arithmetic is NOT reimplemented here: it is
``experiments/c12_deff_core.py``, which calls ``experiments/c12_governed_coverage.py``'s own
``components`` / ``stage_declared_with_curvature`` / ``scaled_chi2_one_dof`` and contains the one
extraction the driver does not expose as a function (its inline S7-TOLERANCE estimator).

TWO MODES
  --verify-frozen   Recompute the IN-SAMPLE numbers from
                    artifacts/c12_phase_probe/errors_n4000.npz through this shared path and assert
                    they reproduce artifacts/c12_governed/coverage.json exactly (all three axes,
                    all three components, all eight fields).  Exits NON-ZERO on any mismatch.
                    This is the proof that the shared path IS the evaluation's path.
  (default)         PILOT: draw with experiments/c12_nonlinear._trial under seed root
                    --seed-root (default 20261207, DISTINCT from the preregistered 20240117),
                    chunked and RESUMEABLE by trial index.  Writes
                    <out-dir>/state.npz (draws) and <out-dir>/summary.json (statistics).

AXES.  AXIS-A (Sigma = cov_err) and AXIS-A-SENS (Sigma = cov_err + declared curvature) are
PROSPECTIVE: their direction and covariance come from the committed declared fixtures and the
deterministic 7-node cubic fit, so nothing measured on the pilot's draws enters them.  AXIS-B
(Sigma = c_emp) is emitted but flagged NON-PROSPECTIVE: its direction AND its covariance are
computed from the very draws being measured, so its deff can never be a predeclared input.

DENOMINATOR.  Half-widths come from the DECLARED covariance only.  ``_trial``'s second return
value (``cov_predicted``) is draw-dependent -- the record is built at the drawn ``beta_true`` --
and is never used here.

    python3 experiments/c12_deff_pilot.py --verify-frozen
    python3 experiments/c12_deff_pilot.py --n-trials 20000 --chunk 200
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
from datetime import datetime, timezone

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_deff_core as core                      # noqa: E402
from experiments import c12_chain as chain                         # noqa: E402
from experiments import c12_nonlinear as nl                        # noqa: E402

CACHE = ROOT / "artifacts" / "c12_phase_probe"
GOVERNED = ROOT / "artifacts" / "c12_governed"

DEFAULT_N_TRIALS = 20000
DEFAULT_CHUNK = 200
DEFAULT_SEED_ROOT = 20261207
DEFAULT_OUT_DIR = "artifacts/c12_deff_pilot"

LOG_LEVEL = "normal"


def say(line: str = "") -> None:
    if LOG_LEVEL == "quiet" and not line.startswith(("DONE", "WROTE", "VERIFY")):
        return
    print(line, flush=True)


# ------------------------------------------------------------------------------------- helpers
def _repo_path(text: str) -> pathlib.Path:
    p = pathlib.Path(text)
    return p if p.is_absolute() else ROOT / p


def _git_provenance() -> dict:
    """HEAD sha and working-tree cleanliness, with a filesystem fallback for the sha."""
    out = {"head_sha": None, "status_clean": None, "status_porcelain_top": None, "source": None}
    try:
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, timeout=20, check=False)
        if sha.returncode == 0:
            out["head_sha"] = sha.stdout.strip()
            out["source"] = "git rev-parse HEAD"
        st = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
                            text=True, timeout=20, check=False)
        if st.returncode == 0:
            lines = [ln for ln in st.stdout.splitlines() if ln.strip()]
            out["status_clean"] = (len(lines) == 0)
            out["status_porcelain_top"] = lines[:20]
            out["status_porcelain_count"] = len(lines)
    except (OSError, subprocess.SubprocessError) as exc:
        out["git_error"] = repr(exc)
    if out["head_sha"] is None:
        head = ROOT / ".git" / "HEAD"
        try:
            text = head.read_text().strip()
            if text.startswith("ref:"):
                ref = text.split(":", 1)[1].strip()
                out["head_sha"] = (ROOT / ".git" / ref).read_text().strip()
                out["source"] = f".git/HEAD -> {ref} (filesystem; no git binary)"
            else:
                out["head_sha"] = text
                out["source"] = ".git/HEAD (detached, filesystem; no git binary)"
        except OSError as exc:
            out["head_error"] = repr(exc)
    if out["status_clean"] is None:
        out["status_clean"] = None
        out["status_note"] = ("git binary unavailable in this environment; cleanliness not "
                              "measurable from the filesystem alone")
    return out


def _axes_with_draws(err):
    """AXIS-A and AXIS-A-SENS (draw-free) plus AXIS-B (draw-derived) for these draws."""
    axes, meta = core.declared_axes()
    return list(axes) + [core.empirical_axis(err)], meta


def _measure(axis, err, meta):
    """Indicator -> driver's estimator -> delta-method MC uncertainty, all through the core."""
    res = core.model_centred_inside(axis["u"], axis["S"], err, meta["mu_bonly"])
    n_trials = int(err.shape[0])
    tol = core.tolerance_records(res["inside"], n_trials)
    mc = core.mc_uncertainty(res["inside"], n_trials)
    driver_stats = {"near-null(j=0)": res["stats"]["near_null"],
                    "strong(j=1)": res["stats"]["strong"],
                    "pooled": res["stats"]["pooled"]}
    for cname in tol:
        tol[cname]["cross_check_max_abs_diff_vs_GOV_components"] = abs(
            tol[cname]["coverage"] - driver_stats[cname])
    out = {
        "prospective": axis["prospective"],
        "prospective_flag": ("PROSPECTIVE -- direction and covariance are draw-free declared "
                             "objects; a deff measured here CAN be predeclared"
                             if axis["prospective"] else
                             "DESCRIPTIVE-ONLY / NON-PROSPECTIVE -- the direction AND the "
                             "covariance are computed from the very draws being measured, so "
                             "this deff can NEVER be a predeclared input"),
        "eigenvectors_of": axis["sigma_source"],
        "note": axis["note"],
        "n_trials": n_trials,
        "components": {},
    }
    for cname in tol:
        rec = dict(tol[cname])
        rec.update({k: v for k, v in mc[cname].items() if k not in rec})
        out["components"][cname] = rec
    return out


# ------------------------------------------------------------------------------ verify-frozen
_COMPARE_FIELDS = ("coverage", "sd_Y", "sd_coverage", "naive_binomial", "design_effect",
                   "reference", "z", "band_2sd_proposal_only")


def _rel_diff(got, want):
    if got is None and want is None:
        return 0.0
    if got is None or want is None:
        return float("inf")
    if isinstance(want, (list, tuple)):
        diffs = [_rel_diff(g, w) for g, w in zip(got, want)]
        return max(diffs) if diffs else 0.0
    if want == 0.0:
        return 0.0 if got == 0.0 else float("inf")
    return abs(got - want) / abs(want)


def verify_frozen() -> int:
    say("=" * 100)
    say("VERIFY-FROZEN  in-sample recomputation of artifacts/c12_governed/coverage.json")
    say("               from artifacts/c12_phase_probe/errors_n4000.npz through the shared path")
    say("=" * 100)
    stored_path = GOVERNED / "coverage.json"
    stored = json.loads(stored_path.read_text())["S7_independence_and_tolerance"]["tolerance"]

    blob = np.load(CACHE / "errors_n4000.npz")
    err = np.asarray(blob["errors"], dtype=float)
    n_trials = int(err.shape[0])
    seed = int(blob["seed"])
    say(f"INPUT        errors {err.shape}  seed {seed}  sha256 "
        f"{core.file_sha256(CACHE / 'errors_n4000.npz')}")
    if seed != int(nl.NL_SEED):
        print(f"VERIFY MISMATCH  npz seed {seed} != NL_SEED {nl.NL_SEED}", file=sys.stderr)
        return 2

    axes, meta = _axes_with_draws(err)
    say(f"DECLARED     s_declared_median {meta['s_curv']!r}; "
        f"cov_error_includes_declared_curvature={meta['cov_error_includes_declared_curvature']}, "
        f"error_channel={meta['error_channel']}; "
        f"curvature variant={meta['cov_error_c_includes_declared_curvature']}, "
        f"{meta['error_channel_c']}")
    say(f"PROVENANCE   experiments/c12_governed_coverage.py sha256 {core.driver_sha256()}")

    n_checks = 0
    n_bad = 0
    for axis in axes:
        rec = _measure(axis, err, meta)
        tag = axis["tag"]
        if tag not in stored:
            print(f"VERIFY MISMATCH  tag {tag!r} absent from coverage.json", file=sys.stderr)
            n_bad += 1
            continue
        want_tag = stored[tag]
        say("-" * 100)
        say(f"TAG          {tag}")
        if set(want_tag) != set(rec["components"]):
            print(f"VERIFY MISMATCH  component keys {sorted(rec['components'])} != "
                  f"{sorted(want_tag)}", file=sys.stderr)
            n_bad += 1
        for cname in rec["components"]:
            got = rec["components"][cname]
            want = want_tag[cname]
            for field in _COMPARE_FIELDS:
                n_checks += 1
                g, w = got[field], want[field]
                same = (g == w) if not isinstance(w, (list, tuple)) else all(
                    (gi == wi) for gi, wi in zip(g, w))
                if g is None or w is None:
                    same = (g is None and w is None)
                rel = _rel_diff(g, w)
                if not same:
                    n_bad += 1
                say(f"  {cname:<15s} {field:<24s} got {g!r:<24s} stored {w!r:<24s} "
                    f"{'BIT-EXACT' if same else 'MISMATCH'}  rel {rel:.3e}")
            xc = got["cross_check_max_abs_diff_vs_GOV_components"]
            say(f"  {cname:<15s} {'cross-check':<24s} |coverage - GOV.components triple| "
                f"{xc:.3e} (0 means the indicator and the driver's own triple agree)")
    say("-" * 100)
    if n_bad:
        print(f"VERIFY FAILED   {n_bad} of {n_checks} target fields differ from coverage.json",
              file=sys.stderr)
        return 1
    say(f"VERIFY PASSED   {n_checks} target fields reproduce EXACTLY (bit-exact floats) from "
        f"errors_n4000.npz through c12_deff_core")
    return 0


# ------------------------------------------------------------------------------------- pilot
def _chol():
    """The preregistered Cholesky factor, exactly as c12_nonlinear.main builds it (:976-982)."""
    odd_block = np.asarray(chain._supply().cov_product_G, dtype=float)[1::2, 1::2]
    try:
        return np.linalg.cholesky(odd_block), 0.0
    except np.linalg.LinAlgError:
        jitter = 1.0e-18 * float(np.max(np.diag(odd_block)))
        return np.linalg.cholesky(odd_block + jitter * np.eye(odd_block.shape[0])), jitter


def _load_state(path, seed_root, n_target):
    if not path.exists():
        return None
    blob = np.load(path)
    stored_root = int(blob["seed_root"])
    done = int(blob["trials_done"])
    errors = np.asarray(blob["errors"], dtype=float)
    if stored_root != seed_root:
        raise SystemExit(f"REFUSED: state {path} has seed_root {stored_root} != {seed_root}")
    if done > n_target:
        raise SystemExit(f"REFUSED: state {path} already holds {done} trials > --n-trials "
                         f"{n_target}; nothing is truncated")
    if errors.shape[0] < done:
        raise SystemExit(f"REFUSED: state {path} says {done} trials but holds "
                         f"{errors.shape[0]} rows")
    return {"seed_root": stored_root, "done": done, "errors": errors}


def _save_state(path, seed_root, n_target, done, errors):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as handle:
        np.savez(handle, seed_root=np.int64(seed_root), n_target=np.int64(n_target),
                 trials_done=np.int64(done), errors=errors)
    os.replace(tmp, path)


def run_pilot(args) -> int:
    out_dir = _repo_path(args.out_dir)
    try:
        out_dir.relative_to(GOVERNED)
    except ValueError:
        pass
    else:
        raise SystemExit(f"REFUSED: out-dir {out_dir} is inside {GOVERNED}; that directory is "
                         "frozen byte-for-byte and this pilot never writes there")
    out_dir.mkdir(parents=True, exist_ok=True)
    state_path = out_dir / "state.npz"
    summary_path = out_dir / "summary.json"

    seed_root = int(args.seed_root)
    n_target = int(args.n_trials)
    chunk = int(args.chunk)
    if seed_root == int(nl.NL_SEED):
        raise SystemExit(f"REFUSED: --seed-root {seed_root} equals NL_SEED {nl.NL_SEED}, the "
                         "preregistered root of the 4000 evaluation draws; the pilot must draw "
                         "from a DISTINCT root so its numbers are independent of them")
    if n_target < 2:
        raise SystemExit("REFUSED: --n-trials must be at least 2 (the estimand is a variance)")
    if chunk < 1:
        raise SystemExit("REFUSED: --chunk must be >= 1")

    say("=" * 100)
    say("C12 DESIGN-EFFECT PILOT")
    say("=" * 100)
    say(f"CONFIG       n_trials {n_target}  chunk {chunk}  seed_root {seed_root}  "
        f"out_dir {out_dir.relative_to(ROOT) if out_dir.is_relative_to(ROOT) else out_dir}")

    var_freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(int(nl.N_FREQ))
    beta_declared = np.asarray(supply.beta, dtype=float)
    chol, jitter = _chol()
    say(f"DRAWS        experiments/c12_nonlinear._trial, SeedSequence([{seed_root}, t]); "
        f"chol {chol.shape} jitter {jitter:.1e}")

    state = _load_state(state_path, seed_root, n_target)
    if state is None:
        errors = np.zeros((n_target, int(nl.N_FREQ), 2), dtype=float)
        done = 0
        say(f"START        0/{n_target} (fresh)")
    else:
        errors = np.zeros((n_target, int(nl.N_FREQ), 2), dtype=float)
        errors[:state["done"]] = state["errors"][:state["done"]]
        done = state["done"]
        say(f"RESUME       {done}/{n_target} from {state_path} (trial-index addressed: chunk "
            f"k+1 continues at t={done}, it does not restart)")

    t0 = time.perf_counter()
    start_done = done
    previous_seed = int(nl.NL_SEED)
    nl.NL_SEED = seed_root
    try:
        while done < n_target:
            stop = min(done + chunk, n_target)
            for trial_index in range(done, stop):
                interleaved, _cov_predicted_draw_dependent = nl._trial(
                    trial_index, var_freq, beta_declared, chol, cov_v, supply)
                errors[trial_index] = interleaved
            done = stop
            _save_state(state_path, seed_root, n_target, done, errors)
            elapsed = time.perf_counter() - t0
            rate = elapsed / max(done - start_done, 1)
            say(f"[trial {done}/{n_target}  elapsed {elapsed:.2f}s  rate {rate * 1e3:.2f} ms/trial "
                f" eta {(n_target - done) * rate:.1f}s]")
    finally:
        nl.NL_SEED = previous_seed
    elapsed_s = time.perf_counter() - t0
    drawn_now = done - start_done
    per_trial_s = elapsed_s / drawn_now if drawn_now else 0.0

    complete = done >= n_target
    err = errors[:done]
    axes, meta = _axes_with_draws(err)

    say("-" * 100)
    say(f"ESTIMATOR    Z_tkj = 1[(proj_tkj - m_kj)^2 <= sigma_kj^2], m = u . mu_bonly, "
        f"sigma^2 = v^T Sigma_k v from the DECLARED covariance;")
    say("             Y_t = mean_k Z_tk (per draw); coverage = mean_t Y_t; sd(Y) = sample sd "
        "ddof=1; sd(coverage) = sd(Y)/sqrt(n);")
    say("             naive = sqrt(p(1-p)/(n*K)); deff = sd(coverage)/naive (pilot's deff^2 = "
        "K sd(Y)^2 / (p(1-p))).")
    say("             MC uncertainty: delta method, relsd(Var Y) = sqrt((mu4-s2^2)/n)/s2, "
        "relsd(deff) = 0.5 sqrt(Var log f) with f = s2 K/(p(1-p)).")
    say(f"             n_trials used = {done}; K = 32 (one component) / 64 (pooled).")

    axis_records = {}
    for axis in axes:
        rec = _measure(axis, err, meta)
        axis_records[axis["tag"]] = rec
        say("-" * 100)
        say(f"AXIS {axis['tag']}")
        say(f"     {rec['prospective_flag']}")
        for cname, c in rec["components"].items():
            deff = c["design_effect"]
            deff_s = "n/a" if deff is None else f"{deff:.6f}"
            rl = c["rel_mc_uncertainty_of_deff"]
            rl_s = "n/a" if rl is None else f"{rl:.4f}"
            say(f"     {cname:<15s} coverage {c['coverage']:.10f}  sd(Y) {c['sd_Y']:.6e}  "
                f"sd(cov) {c['sd_coverage']:.6e}  naive {c['naive_binomial']:.6e}  "
                f"deff {deff_s}  "
                f"relsd(VarY) {c['rel_mc_uncertainty_of_Var_Y']:.4f}  relsd(deff) {rl_s}")

    summary = {
        "script": "experiments/c12_deff_pilot.py",
        "shared_path": "experiments/c12_deff_core.py -> experiments/c12_governed_coverage.py",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "what_this_is": (
            "Design-effect pilot for the C12 model-centred coverage statistic, on draws that the "
            "governed evaluation never used. Purpose: supply a deff and its Monte-Carlo "
            "uncertainty that can be PREDECLARED before the numbers it will be applied to."),
        "complete": bool(complete),
        "n_trials_scheduled": n_target,
        "n_trials_accrued": int(done),
        "chunk_size": chunk,
        "n_chunks_this_run": int(np.ceil(drawn_now / chunk)) if drawn_now else 0,
        "seed_root": seed_root,
        "seed_root_note": (f"distinct from NL_SEED {int(nl.NL_SEED)}={previous_seed} (the "
                           "preregistered root of the 4000 evaluation draws)"),
        "draw_generator": {
            "call": "experiments.c12_nonlinear._trial(t, freq, beta_declared, chol, cov_v, "
                    "supply)",
            "rng": "np.random.default_rng(SeedSequence([seed_root, t]))",
            "seed_monkeypatch": "c12_nonlinear.NL_SEED is set to seed_root for the draw loop and "
                                "restored afterwards; no source change, default behaviour of "
                                "_trial is untouched",
            "draw_dependent_object_discarded": (
                "_trial's second return value (cov_predicted, built at the drawn beta_true) is "
                "discarded and never used; every denominator here is the DRAW-FREE declared "
                "covariance"),
        },
        "declared_inputs": {
            "s_declared_median": {"value": meta["s_curv"],
                                  "bound_at": "artifacts/c12_phase_probe/reconcile.json"
                                              "['s_declared_median'] (read by "
                                              "c12_deff_core.s_declared_median)"},
            "cubic_map": {"grid": "u_j = j*s/3, j=-3..3",
                          "fit": "np.linalg.lstsq on [u, u^2, u^3] through 7 deterministic calls "
                                 "of c12_phase_path_probe.err_at (no RNG)"},
            "mu_bonly": "coef[1] * s^2 (c12_nonlinear.py:777 precedent), the model centre",
            "cov_err": "c12_phase_path_probe.stage_declared(...).cov_error (AXIS-A Sigma)",
            "cov_err_curvature": "c12_governed_coverage.stage_declared_with_curvature(...) "
                                 "(AXIS-A-SENS Sigma)",
            "fixtures": "c12_chain._freq_axis / _supply (cov_product_G, beta) / _cov_v",
            "chi2_1_reference": "c12_governed_coverage.scaled_chi2_one_dof()",
            "gaussian_reference": "c12_governed_coverage.CHI2_1_COVERAGE",
        },
        "estimator_in_words": (
            "Per bin k and component j the projection of the draw's interleaved (Re, Im) error on "
            "the axis direction is compared with the model's predicted mean m_kj and the declared "
            "half-width sigma_kj; the indicator is 1 when the projection is within sigma. Y_t is "
            "the mean of the 32 (component) or 64 (pooled) indicators of draw t; coverage is the "
            "mean of Y_t; sd(coverage) is the sample sd of Y_t divided by sqrt(n); the naive "
            "binomial sd pretends the indicators of one draw are independent; the design effect "
            "is sd(coverage)/naive."),
        "mc_uncertainty_method": (
            "delta method, plug-in sample moments, first order: Var(s2) ~= (mu4 - s2^2)/n so "
            "relsd(Var Y) = sqrt(mu4 - s2^2)/(s2 sqrt(n)); deff = sqrt(f) with f = s2 K/(p(1-p)) "
            "and Var(log f) = Var(s2)/s2^2 + ((1-2p)/(p(1-p)))^2 Var(p) - "
            "2/s2 ((1-2p)/(p(1-p))) Cov(s2,p), Var(p) = s2/n, Cov(s2,p) = mu3/n, so "
            "relsd(deff) = 0.5 sqrt(Var(log f)). No bootstrap is run."),
        "git": _git_provenance(),
        "provenance_hashes": {
            "experiments/c12_governed_coverage.py": core.driver_sha256(),
            "experiments/c12_deff_core.py": core.file_sha256(
                ROOT / "experiments" / "c12_deff_core.py"),
            "experiments/c12_deff_pilot.py": core.file_sha256(
                ROOT / "experiments" / "c12_deff_pilot.py"),
            "artifacts/c12_phase_probe/reconcile.json": core.file_sha256(
                CACHE / "reconcile.json"),
        },
        "timing": {
            "elapsed_s_this_run": elapsed_s,
            "trials_this_run": int(drawn_now),
            "per_trial_s": per_trial_s,
            "projected_s_to_fill_n_trials_from_zero": per_trial_s * n_target,
            "state_npz_bytes": (state_path.stat().st_size if state_path.exists() else None),
            "state_write_note": ("state.npz is rewritten whole on every chunk (the full "
                                 "(n_trials, 32, 2) array), so a full run rewrites "
                                 f"{n_target * 32 * 2 * 8 * np.ceil(n_target / chunk) / 1e9:.2f}"
                                 " GB cumulatively"),
        },
        "axes": axis_records,
        "prospective_split": {
            "prospective": [a["tag"] for a in axes if a["prospective"]],
            "descriptive_only_NON_prospective": [a["tag"] for a in axes if not a["prospective"]],
            "note": ("AXIS-A and AXIS-A-SENS are prospective (draw-free declared covariances). "
                     "AXIS-B's c_emp and its direction come from the evaluation draws, so its "
                     "deff can never be a predeclared input; it is emitted flagged."),
        },
    }
    tmp = summary_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(summary, indent=2, sort_keys=False) + "\n")
    os.replace(tmp, summary_path)
    say("=" * 100)
    say(f"DONE         {done}/{n_target} trials, complete={complete}; "
        f"{drawn_now} drawn this run in {elapsed_s:.2f}s ({per_trial_s * 1e3:.2f} ms/trial)")
    say(f"WROTE        {summary_path.relative_to(ROOT) if summary_path.is_relative_to(ROOT) else summary_path}")
    return 0


def parse_args(argv=None):
    ap = argparse.ArgumentParser(
        description="C12 design-effect pilot; --verify-frozen proves the shared path.")
    ap.add_argument("--verify-frozen", action="store_true",
                    help="recompute the in-sample numbers and compare with coverage.json")
    ap.add_argument("--n-trials", type=int, default=DEFAULT_N_TRIALS,
                    help=f"scheduled trial count (default {DEFAULT_N_TRIALS})")
    ap.add_argument("--chunk", type=int, default=DEFAULT_CHUNK,
                    help=f"trials per save chunk (default {DEFAULT_CHUNK})")
    ap.add_argument("--seed-root", type=int, default=DEFAULT_SEED_ROOT,
                    help=f"seed root for the pilot draws (default {DEFAULT_SEED_ROOT}; must "
                         f"differ from NL_SEED {int(nl.NL_SEED)})")
    ap.add_argument("--out-dir", default=DEFAULT_OUT_DIR,
                    help=f"output directory (default {DEFAULT_OUT_DIR})")
    ap.add_argument("--log-level", default="normal", choices=("normal", "quiet"))
    return ap.parse_args(argv)


def main(argv=None) -> int:
    global LOG_LEVEL
    args = parse_args(argv)
    LOG_LEVEL = args.log_level
    if args.verify_frozen:
        return verify_frozen()
    return run_pilot(args)


if __name__ == "__main__":
    sys.exit(main())
