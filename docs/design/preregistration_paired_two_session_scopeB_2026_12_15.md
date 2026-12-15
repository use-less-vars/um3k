# Preregistration -- paired two-session acquisition: Scope B + six-combination uniform-fill control arm

| Field | Value |
| --- | --- |
| Status | **DRAFT -- SUBMITTED FOR TE REVIEW, NOT AUTHORISED** |
| Date | 2026-12-15 |
| Branch | ui/revive |
| Governing ruling | `docs/design/te_ruling_2026_12_15_repeatability_round8.md` (round 8, 2026-12-15, BINDING; further acquisition ACCEPTED IN PRINCIPLE, NOT AUTHORISED; publication BLOCKED) |
| Configuration manifest | `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv` (30 rows = 30 configuration keys; committed together with this document) |
| Selected scope | Scope B: 3 physical boxes at 3 mesh spacings and 2 closure conditions, plus the control arm of 6 uniform-fill control combinations |
| Configuration keys | 30 (18 physical + 12 control) |
| Session blocks | 2, independently launched: `s1`, `s2` |
| Solves | 60 = 30 keys x 2 blocks (one solve per closure per dx per block) |
| Threshold | No T_id proposed; no aggregation rule frozen; no dx extrapolation; no box-boundary correction |
| Authorisation | **NONE.** No solve may be launched under this document until the TE has reviewed and authorised it. |

This document implements the six preregistration items required by the round-8 ruling. The
measurement object, the admissibility conditions and the permitted wording are taken from that
ruling. Operational details that the ruling leaves to the proposer are marked as proposals and are
listed together in section 13 for the TE to confirm or reject.

---

## 1. Why this run exists

Round 8 settled what the measurement object is: the paired closure difference

    Delta_beta_closure(c) = beta_pec_box(c) - beta_open(c),

measured within configuration-matched and session-matched records. It ruled that common-mode
cancellation must not be assumed when the two closures are subtracted -- the paired quantity itself
must be measured -- and that the observed non-cancellation is partial and configuration dependent.
It also ruled that a numerical T_id is NOT YET ASSESSABLE, that no dx extrapolation model is
admitted, that box-boundary perturbation is deferred, that a uniform-fill control threshold may not
be transferred to physical boxes, and that a numerical threshold must not be selected by picking
the largest, smallest or most convenient observed value after the fact.

What round 8 does not supply is a floor. The existing record (72 record files on disk, 70 used,
2 skipped_budget) was produced across sessions whose provenance was not recorded, and the ruling
states that the historical baseline cannot serve as a controlled session block. A floor therefore
requires new acquisition with recorded provenance. Round 8 accepts such a two-session paired
acquisition in principle, and authorises it only after a complete preregistration is committed,
hashed and reviewed.

This document is that preregistration. It freezes: the configuration list and the fields that must
match (section 3); the two session blocks, environment, libraries, thread settings and provenance
(section 4); the closure-pair execution and retention rules (section 5); the paired quantity and the
two paired mesh steps (section 6); the separate reporting of mesh changes and session changes
(section 7); the handling of missing, failed and mismatched records (section 8); the acceptance
criterion (section 9); and the wording that may and may not appear in the result document
(section 10).

---

## 2. Scope decision

### 2.1 What the ruling offers

Round 8 names two legitimate scopes and forbids conflating them:

- **Scope A** -- classify all 11 physical closure-gap configurations: all 11 exact configurations
  from the committed sensitivity CSV, each with both closures at dx = 0.4, 0.2, 0.1333 mm, two
  independently launched session blocks.
- **Scope B** -- the same paired three-level, two-session design limited to the three configurations
  that exhibited non-cancelling session variation. Conclusions then apply only to those three and
  cannot be transferred to the other eight.

In both scopes the six uniform-fill control combinations are a required control arm, not a
substitute for the physical-box measurements.

### 2.2 Scope B is proposed, with the control arm

**Proposal to the TE: Scope B + the six-combination control arm, two session blocks, 30 keys per
block, 60 solves in total.**

The three configurations whose paired closure gap changed between baseline and repeat generation
(committed sensitivity study `196567c`) are:

| # | box W x H (mm) | dx (mm) | paired-gap change (rad/m) |
| --- | --- | --- | --- |
| 1 | 12.8 x 4.0 | 0.4 | +7.807443580531981e-11 |
| 2 | 6.4 x 8.8 | 0.4 | +1.0155076779483352e-10 |
| 3 | 9.6 x 8.8 | 0.4 | -1.9554136088117957e-10 |

The other eight physical closure-gap configurations were unchanged between generations and are
**not** part of this scope: eps4.4 dx0.2 H4 W6.4; eps4.4 dx0.2 H4 W12.8; dx0.4 H4 W6.4;
dx0.4 H4 W9.6; dx0.4 H4 W16; dx0.4 H4 W19.2; dx0.4 H8.8 W12.8; dx0.4 H8.8 W19.2. No statement of
this acquisition may be extended to them.

Because the three affected rows live in three distinct boxes and the three-level ladder requires
dx = 0.4, 0.2 and 0.1333 mm at each of those boxes, Scope B as implemented here covers
3 boxes x 3 dx = 9 physical configurations x 2 closures = 18 physical keys, plus 12 control keys.

One consequence is worth recording explicitly: the box W12.8 x H4.0 is also one of the eight
unchanged rows, at dx = 0.2. That particular record will exist as a by-product of the ladder. It is
reported as a datum; it is not classified by this acquisition and it does not make the other eight
configurations covered.

### 2.3 Cost of the two scopes (runner prediction model)

The wall-time and memory figures are the predictions of `predict()` in
`tools/host/mode_convergence/run_mode_convergence.py` (line 494): predicted_gb = n_dof^2 * 16 * 6
bytes, predicted_wall_s = 28.90 * (n_dof / 1603)^3.

| Quantity | Scope B (proposed) | Scope A |
| --- | --- | --- |
| physical boxes | 3 | 9 |
| physical keys per block | 18 | 54 |
| control keys per block | 12 | 12 |
| keys per block | 30 | 66 |
| solves, two blocks | 60 | 132 |
| predicted wall, one block | 43.60 h | 377.89 h |
| predicted wall, two blocks | 87.2 h | 755.8 h (31.5 days) |
| largest predicted_gb | 32.586 | 129.8 |
| --max-gb required | 48 | about 130 |
| scope of any conclusion | the 3 listed boxes only | all 11 physical configurations |

Within Scope B the six dx = 0.1333 mm physical solves dominate: 39.77 h of the 43.60 h predicted
per block (W12.8/H4.0 10757 + 9910 s; W6.4/H8.8 14559 + 13364 s; W9.6/H8.8 48818 + 45762 s; open +
pec_box respectively). The W9.6/H8.8 dx = 0.2 pair adds 4313 + 3914 s, the controls 0.32 h in
total, and the remaining seven keys are cheap. In Scope A, 12 of the 18 dx = 0.1333 mm rows exceed
the runner default of 12 GB and 4 exceed 48 GB (W12.8/H8.8 57.8 and 55.8 GB; W19.2/H8.8 129.8 and
126.1 GB; those two W19.2/H8.8 rows alone are 210.9 h per block).

### 2.4 Honesty about the cost model

The wall model is unvalidated at this size. Against the two measured dx = 0.1333 mm records it
over-predicts by a factor of about 1.55 to 1.85 (control eps1 open: 286.4 s predicted, 185.3 s
measured; grid W6.4 H4.0 dx0.1333 open: 1349 s predicted, 729.6 s measured), so two blocks of
87.2 h predicted correspond to roughly 50 h of real wall time. The RAM model is documented as
over-predicting by about 3x. There is also a stale in-code comment at
`run_mode_convergence.py:329` stating that the two W6.4/H8.8 dx = 0.1333 mm solves took
"~20-28 h EACH", which disagrees with the predictor's 4.04 h and 3.71 h for those two keys. The
disagreement is recorded here rather than resolved; the predictor has never been checked above
n_dof of about 6000. The consequence for the plan is bounded because the driver is restartable and
prints per-key elapsed time against prediction, so a mis-estimate costs a resumed run, not a lost
one.

---

## 3. Item 1 -- exact configuration list and the specification fields that must match

### 3.1 The list

The configuration list is the committed manifest
`docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv`, 30 rows, one per
configuration key, with columns:

    arm, key, closure, box_w_mm, box_h_mm, dx_mm, eps_r, strip_w_mm, sub_h_mm, f_ghz,
    spec_hash, predicted_n_dof, predicted_gb, predicted_wall_s, existing_record_status

It is the normative list. If this document and the manifest disagree, the manifest governs the list
of configurations and this document governs the procedure.

**Physical arm (`arm = scopeB_physical`, 18 rows).** Boxes W x H = 12.8 x 4.0, 6.4 x 8.8 and
9.6 x 8.8 mm; dx = 0.4, 0.2 and 0.1333 mm; closure in {open, pec_box}; eps_r = 4.4,
strip_w_mm = 3.2, sub_h_mm = 1.6, f_ghz = 6.0.

**Control arm (`arm = control`, 12 rows).** One box, W x H = 6.4 x 2.4 mm, uniform fill,
eps_r in {1.0, 4.4}; dx = 0.4, 0.2 and 0.1333 mm; closure in {open, pec_box}; strip_w_mm = 3.2,
sub_h_mm = 1.6, f_ghz = 6.0. Control specs additionally carry `uniform_eps` and `guard: false`.

Keys follow the runner's `case_key()` (line 223): `{closure}__W{W}mm_H{H}mm_dx{dx}mm`, with the
suffix `__eps1_uniform` or `__eps4.4_uniform` appended for the control rows.

The `existing_record_status` column is informational: 22 keys have an `ok` record from earlier
campaigns, 2 were `skipped_budget`, 6 have no record at all. Those records are **not** used. Both
session blocks solve all 30 keys in fresh output directories, as section 5 requires.

### 3.2 The fields that must match, and how the match is checked

Within one configuration the two closure members of a pair must agree in **every** specification
field except `closure`:

    box_w_mm, box_h_mm, dx_mm, eps_r, f_ghz, strip_w_mm, sub_h_mm
    (+ uniform_eps, guard for the control keys)

`spec_hash` (runner line 234) is `sha256(json.dumps(spec, sort_keys=True))[:16]` over the whole
spec dict including `closure`, so the two members of a pair deliberately have different
spec_hash values. The manifest carries the full 16-hex-digit hash for each of the 30 keys.

The analysis performs, per record:

1. `record["key"]` equals the manifest key;
2. the field-by-field comparison of `record["spec"]` against the manifest rows for that key;
3. the field-by-field comparison of the two closure members against each other, on all fields
   except `closure`;
4. recomputation of `sha256(json.dumps(record["spec"], sort_keys=True))[:16]` from the record
   itself and comparison with the manifest `spec_hash`;
5. `record["status"] == "ok"`;
6. `record["mode2d_dense_max"] == 1e9`;
7. `record["result"]["n_dof"]` equals the manifest `predicted_n_dof` -- the predictor computes
   n_dof deterministically from the spec, so a difference means the discretisation changed and the
   record does not belong to this preregistration.

Any failure of items 1-7 makes that record unusable and its configuration NOT admissible
(section 8). No other field is treated as part of configuration matching; in particular session,
timestamp and wall time are provenance, not configuration.

---

## 4. Item 2 -- session blocks, environment, libraries, thread settings, provenance

### 4.1 Two blocks, independently launched

Two blocks, `s1` and `s2`, each of 30 solves -- both closures at every configuration key. Each block
is a single operator-launched process, run to completion, with its own fresh output directory:

    tools/host/mode_convergence/out/paired/pairedB/s1/
    tools/host/mode_convergence/out/paired/pairedB/s2/

Each contains `cases/<key>.json` for the 30 records and one `meta.json` for the block. A shared or
resumed directory would silently turn the second block into a repeat of the first, so the two
directories are never reused for a different block, and a block is never continued in the other
block's directory.

`s2` is launched only after `s1` has ended. The driver refuses to start `s2` while an `s1` meta.json
lacks an `ended` value. Interpretation submitted for confirmation: "independently launched, fully
recorded session blocks" is read as two separately launched processes on the same machine, each
with its own recorded provenance, not as two machines (section 13, point 5).

### 4.2 Environment, libraries, thread settings

Before the first solve of each block the driver records, in `meta.json`, following the precedent of
`tools/host/mode_convergence/run_repeatability.py` (meta_entry, lines 369-396):

    tag "pairedB", block ("s1" | "s2"), out_dir, keys (the 30 manifest keys, in manifest order),
    thread_env_set, inherited_thread_env, platform, python, numpy, scipy, cpu_count,
    started, ended

The four BLAS/OMP thread variables are pinned to 1 for the whole block, in the driver's own
process environment before numpy is imported, and are also passed on the command line so that an
early import cannot escape them:

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

The round-7 repeatability run recorded, on this host: platform
Linux-7.0.0-44-generic-x86_64-with-glibc2.39, python 3.12.3, numpy 1.26.4, scipy 1.11.4,
cpu_count 12, with all four variables unset. Those values are the expectation, not a substitute
for recording: the actual values are read fresh in each block, and the two blocks' records must
agree on platform, python, numpy, scipy, cpu_count and thread_env_set for the acquisition to be
admissible.

Solves run serially, one at a time, as in the existing runner (`--jobs 1`), so that no two solves
share memory and the recorded `rss_mb_highwater` is meaningful.

### 4.3 Production provenance

`meta.json` additionally records, beyond the repeat precedent:

- `repo_head` -- `git rev-parse HEAD` at block start;
- `prereg_sha256` -- the sha256 of this document and of the manifest CSV;
- `ruling_sha256` -- the sha256 of `docs/design/te_ruling_2026_12_15_repeatability_round8.md`;
- `runner_sha256` and `driver_sha256` -- the sha256 of the runner and driver files actually used;
- `records_sha256` -- a list of (key, sha256 of the record file) for every record produced in the
  block, appended as each record is written;
- `failures` -- every failed attempt with key, timestamp and reason.

Freeze rules for the interval from the launch of `s1` to the end of `s2`:

- no commit that touches `emfit/` or any `tools/host/mode_convergence/*.py` file;
- `repo_head` recorded in `s1` and in `s2` must be identical;
- the driver and the analysis script are committed, with their sha256 in `meta.json`, before `s1`
  starts, and are not edited afterwards.

The driver is to be written only after the TE authorises this document. Proposed interface:

    python3 tools/host/mode_convergence/run_paired_scopeB.py --block s1 --max-gb 48

Operator command, block s2 identical with `--block s2`:

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
      python3 tools/host/mode_convergence/run_paired_scopeB.py --block s1 --max-gb 48

The driver is restartable: re-running the same command resumes the same block, skipping keys that
already hold an `ok` record whose spec_hash matches the manifest, and it prints one progress line
per key (key, predicted wall, elapsed, remaining ETA for the block) so the operator can watch it
and see when it is done.

---

## 5. Item 3 -- closure-pair execution and retention rules

Execution:

1. Within a block each configuration key is solved once. The two closures of a pair are solved in
   the same block, back to back in manifest order, so the pair is same-session by construction.
2. One solve per closure per dx per block. This is a deterministic sensitivity study: no nominal
   repeats are added inside a block and three bit-identical records are not three observations.
3. A key that fails is retried inside its own block by the driver (bounded by a fixed retry count,
   each attempt logged in `failures`) and never in the other block. A key that cannot be produced
   inside its block stays missing.
4. `--max-gb` is frozen at 48. The largest predicted requirement in Scope B is 32.586 GB. If a
   solve exceeds 48 GB the key is recorded as a budget failure and the acquisition reports it as
   missing; the cap is not raised after the fact.
5. `s2` does not start until `s1` has ended. Nothing in `s2` depends on the values found in `s1`.

Retention:

6. Raw records (`cases/<key>.json`, 30 per block) stay on disk in the block directory. They are
   **not** tracked in git -- `.gitignore` line 52 ignores `tools/host/*/out/` and there is no
   negation for mode_convergence -- so they must not be cited as versioned evidence.
7. The committed evidence is: both `meta.json` files, the record fingerprint list
   (`records_sha256`), and the derived table produced by the analysis script, plus the manifest and
   this document. The fingerprint list is what makes the untracked raw records checkable: the
   analysis recomputes every sha256 and fails loudly if a record does not match.
8. No record is deleted or overwritten after a block ends. A re-run of a block after it has
   completed is a new deviation (section 12), not a refresh.
9. The analysis script (`analyse_paired_scopeB.py`, proposed) is committed before `s1` starts,
   recomputes every hash, re-derives every quantity from the raw records, and exits non-zero on any
   mismatch.

---

## 6. Item 4 -- the paired quantity and the two paired mesh steps

Fixed sign convention:

    Delta_beta_{s,c}(dx) := beta_{s,c,pec_box}(dx) - beta_{s,c,open}(dx)     [rad/m]

with s in {s1, s2} the session block, c the configuration (box, arm) and dx the mesh spacing. This
is the same sign convention as the committed sensitivity study (gap = beta(pec_box) - beta(open)).
Every derived number is reported next to the four raw beta values it comes from, so any reader can
recompute it under the opposite sign.

Paired mesh steps, per session and per configuration box c (unit rad/m):

    M_{s,1}(c) = Delta_beta_{s,c}(0.2)    - Delta_beta_{s,c}(0.4)
    M_{s,2}(c) = Delta_beta_{s,c}(0.1333) - Delta_beta_{s,c}(0.2)

Each is a directly measured change in the target quantity, computed inside one session from one
session's closure pairs. They are mesh-sensitivity measurements, not bounds on the error at the
finest mesh: a small final step is evidence of stability over that step, not proof of convergence
to a continuum value. No extrapolation to dx -> 0 is performed, no functional form is fitted, and
no box-boundary correction is applied.

---

## 7. Item 5 -- separate reporting of mesh changes and session changes

The result document reports, for each of the three physical boxes and for each control
combination:

**(a) Per dx, per session -- the paired value.** beta_open and beta_pec_box for `s1` and for `s2`,
and the two paired values Delta_beta_{s1,c}(dx) and Delta_beta_{s2,c}(dx).

**(b) Per dx -- the session change of the paired value.**

    S(c, dx) = Delta_beta_{s2,c}(dx) - Delta_beta_{s1,c}(dx)

**(c) Per configuration box -- the mesh changes, per session.** M_{s1,1}(c), M_{s1,2}(c),
M_{s2,1}(c), M_{s2,2}(c), reported separately for each session and for each step, never combined
into one number.

Mesh changes and session changes are reported in separate tables and are never summed,
quadrature-combined, maximised into a single scalar, or compared to each other to form a
threshold. The ruling is explicit that a maximum observed step, a sum of steps or a quadrature
combination is not automatically a valid error bound, and that the numerical T_id is not to be
selected after seeing results.

No aggregation rule is frozen in this document and none is needed: **no numerical T_id is proposed
by this acquisition.** The acquisition supplies per-configuration paired records for a subsequent
threshold ruling. If the TE wishes the acquisition also to emit an empirical aggregation, the rule
would have to be frozen in this document before authorisation and explicitly labelled empirical;
none is proposed here (section 13, point 4).

---

## 8. Item 6 -- missing, failed and mismatched records

Definitions. A record is **usable** only if the seven checks of section 3.2 pass and its
`timestamp` lies inside its own block's [started, ended] interval taken from that block's
`meta.json`. A configuration key is **complete** in a block if its record is usable, and a closure pair is
complete at (box, arm, dx) when both of its keys are. A configuration unit (box, arm, dx) is
**admissible** only if all four of its records exist and are usable -- two closures x two blocks --
and both blocks agree on the recorded environment. A box-and-arm ladder is complete only if all
three of its units are.

Handling:

1. **Failed solve** (error status, crash, killed, budget exceeded): the driver logs the attempt in
   `failures` and retries inside the same block as in section 5.3. If no usable record results, the
   key is missing.
2. **Missing record**: the configuration is NOT admissible. It is reported as such with the reason.
   The remaining quantities of that configuration are reported as NOT DETERMINED, not computed from
   a partial set.
3. **Mismatch** of spec, spec_hash, n_dof, mode2d_dense_max, environment, repo_head or timestamp
   window: the record is unusable, the configuration is NOT admissible, and the mismatch is
   reported in full.
4. **Never remedied by re-solving to obtain a better-looking value.** No key is re-solved because
   its value was inconvenient, no configuration is substituted, no dx level is dropped after seeing
   results, no configuration is added to replace a failed one, and no extra repeats are inserted.
   The one permitted remedy is the in-block retry of an outright failure, and every attempt is
   logged.
5. **Environment mismatch between blocks**: the entire acquisition is not admissible as
   preregistered evidence, and it is reported that way.
6. **Not determined stays not determined.** Where a required record is absent the corresponding
   entry of the derived table reads NOT DETERMINED with the reason, in the same way round 8 left
   the six undetermined sensitivities undetermined.
7. **Any abort is a recorded outcome.** If `s2` is not run, or a block is stopped part-way, that is
   reported as an incomplete acquisition, not as a deviation, and nothing in the partial data is
   upgraded to primary paired evidence.

---

## 9. Acceptance criterion (verbatim from the round-8 ruling)

> **Acceptance criterion:** the acquisition passes as a complete paired-resolution evidence set
> only if every preregistered pair and provenance requirement is satisfied. It supports a stable
> empirical resolution assessment only where both sessions show a consistent refinement trend and
> the finest-step changes and session difference are reported. If the trend changes sign, grows, or
> differs materially between sessions, that configuration receives **NOT YET ASSESSABLE**, not a
> widened threshold.

Operationally, in this document's terms: the criterion is applied per configuration unit, where a
unit is one (box, eps arm, dx) combination and carries one closure pair per session block. There
are 15 units: 3 boxes x 3 dx = 9 physical units, plus 1 box x 2 eps x 3 dx = 6 control units;
15 units x 2 closures x 2 blocks = 60 records = 60 solves. Every unit must have all four of its
records usable and both blocks' provenance intact. Per unit the result document reports M_{s,1}
and M_{s,2} for each session in full, reports S(c,dx) at every dx, and makes the trend statement
separately for each session. No aggregate is computed. Where the observed trend changes sign,
grows, or differs materially between the sessions, the unit receives NOT YET ASSESSABLE, and no
threshold is widened.

---

## 10. Wording: what may and may not appear

**May appear.** The method statement the ruling permits in Q2.2:

> The closure-paired session difference is measured directly. Session-associated variation cancels
> exactly in some tested pairs, but not in all. No common-mode cancellation is assumed in the
> resolution assessment.

**May not appear.** The two Q6.1 statements -- "No closure difference resolved above the stated
identity-resolution threshold at this configuration" and "A closure difference is resolved above
the stated identity-resolution threshold at this configuration" -- require a valid, independently
established T_id(c), and no T_id is frozen for any configuration. They therefore must not be used.
For the same reason the Q3 phrasing "not resolved above the measured paired mesh/session
variation" is not used: it presupposes a frozen empirical threshold rule, and none is frozen.

Numbers are reported with their definition and their provenance. No configuration receives a
resolved/unresolved label from this acquisition.

---

## 11. What is NOT claimed

1. No continuum error bound, and no bound on the error at the finest mesh.
2. No dx -> 0 extrapolation.
3. No box-boundary correction or boundary-perturbation sensitivity.
4. No conclusion about the eight physical closure-gap configurations outside the three boxes.
5. No transfer of a control-box result or threshold to any physical box.
6. No universal T_id, and no configuration-specific T_id.
7. No statistical guarantee over future sessions: two sessions are a limited empirical comparison.
8. No change to solver physics, and no change to any frozen document.
9. No absorption of the anomalous control gap (6.575405109288113e-09 rad/m at eps_r = 1.0,
   dx = 0.1333 mm) into a larger floor. It is re-measured in both blocks and reported as it comes
   out; if it persists it remains a resolved control discrepancy.

---

## 12. Deviation policy

Any change after TE authorisation -- to the manifest, to `--max-gb`, to the block layout or tag, to
the thread settings, to the driver or the analysis script, or an added or removed configuration --
is a deviation. A deviation is recorded in an appended section at the end of this document (the
existing text is never rewritten), committed with its own hash and the hash of the amended
manifest, and the affected blocks are not admissible as preregistered evidence until the TE rules
on it. Running the blocks late, or running them on a busier machine, is not a deviation; producing
different provenance than recorded is.

---

## 13. Points put to the TE for decision before authorisation

1. **Scope**: confirm Scope B (3 boxes, 60 solves) rather than Scope A (9 boxes, 132 solves,
   755.8 h predicted), and confirm that conclusions are stated for the three listed boxes only.
2. **Budget cap**: confirm `--max-gb 48` as frozen (largest predicted requirement 32.586 GB).
3. **Layout and tag**: confirm `pairedB`, `out/paired/pairedB/s1/` and `/s2/`, fresh directories,
   two separate operator invocations, `s2` only after `s1` has ended.
4. **Aggregation**: confirm that no empirical aggregation rule and no T_id are to be produced by
   this acquisition (none is proposed).
5. **Sessions on one machine**: confirm that two independently launched, separately recorded
   processes on the same host satisfy "two independently launched session blocks".
6. **Cost**: confirm acceptance of an estimated 50 h real wall time (87.2 h predicted) for the two
   blocks, run as two restartable operator-launched jobs.

**No run is authorised until the TE has reviewed this document.**
