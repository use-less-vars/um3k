# Preregistration: paired two-session acquisition, Scope B (revision 3, corrected successor to revision 2)

**REVISION 3 (CORRECTED SUCCESSOR TO REVISION 2) -- SUBMITTED FOR TE REVIEW; NOT AUTHORISED. No solve may be launched under this document until the TE has reviewed it and issued a separate launch authorisation.**

| field | value |
| --- | --- |
| document | `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.md` (revision 3) |
| date | 2026-12-17 |
| branch | `ui/revive` |
| status | submitted for TE review; acquisition NOT AUTHORISED |
| governing ruling | `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md`, 2026-12-15, BINDING, sha256 `74261d2fdb8ccb44bd934d671868d3b459d6932040cb59bdee1a66b0ba42c9c2` |
| incident ruling | `docs/design/paired_scopeB_incident_2026_12_16.md`, section 12 (TE ruling of 2026-12-16 on the aborted `pairedB` acquisition), BINDING |
| inherited ruling | `docs/design/te_ruling_2026_12_15_repeatability_round8.md`, 2026-12-15, BINDING, sha256 `b2bc3c0aee4135cc92caaf04974bd190c5c2fb780003a356cb97180228485361` |
| superseded documents | `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md` (revision 2) and `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md` (revision 1 draft); both retained unmodified in git as submitted documents |
| configuration manifest | `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.configs.csv`, 30 rows, 17 columns, byte-identical to the revision 2 manifest, sha256 `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab` |
| retention evidence | `docs/design/paired_scopeB_retention_evidence.md`, 151 lines, sha256 `5b76604b2ca652cb3042fb2ba8b7880a3e2d9a203e2f7bde98951e151a01ee95` |
| scope | Scope B; 30 keys per block (18 physical + 12 control); 2 blocks (s1, s2); 60 solves |
| acquisition command | `python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py --block s1 --max-gb 48 [--ruling PATH]` then `python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py --block s2 --max-gb 48` |
| analysis command | `python3 tools/host/mode_convergence/analyse_paired_scopeB_rev3.py` |
| tag / output directories | tag `pairedB_rev3`; pair directory `tools/host/mode_convergence/out/paired/pairedB_rev3/` holding the anchor `pair.json` and the blocks `s1/` and `s2/` |
| authorisation | NONE; a separate launch authorisation from the TE is required |

## Status of this document

This is the corrected successor to the revision 2 preregistration
`docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md`. Revision 2 was implemented as
`run_paired_scopeB.py` / `analyse_paired_scopeB.py`, and its acquisition `pairedB` was started and then
**aborted**. The failure is recorded in `docs/design/paired_scopeB_incident_2026_12_16.md` and ruled on by the
TE on 2026-12-16 (section 12 of that document). In one sentence: the revision 2 driver re-read
`git rev-parse HEAD` on every launch and stored it in `meta.json`, so the first incarnation of `s2` recorded a
different head than `s1` (the intervening commits were documentation-only; all 62 recorded source hashes were
identical), and the revision 2 analysis treated the differing head as a cross-block identity failure. The TE
ruled the `pairedB` acquisition **NOT ADMISSIBLE**, accepted the 62-hash identity evidence, refused to amend
the revision 2 rules after the fact, required the partial output to be retained, and ordered a fresh
acquisition under a new preregistration in which the frozen source revision is separated from the per-launch
git head.

What changed in revision 3 (all of it provenance; none of it scientific):

- a write-once anchor file `pair.json` is created by the first `--block s1` launch and records the frozen
  provenance: `frozen_source_revision`, the governing documents, `source_hashes` and their flat expansion
  `file_hashes`. It is never rewritten; every later launch only reads it;
- the git head of a launch is **informational** and is recorded only as `incarnations[i]["incarnation_head"]`;
  the key `repo_head` does not exist in a revision 3 `meta.json`;
- **Policy B** is adopted: commits anywhere in the repository are permitted during the acquisition, except
  that no **protected path** (the files of the frozen source-hash manifest and the governing documents) may
  change between pair creation and the end of `s2`. Compliance is verified file by file against the frozen
  manifest at every launch, immediately before every solve, at block end, and at analysis time;
- Level-1 checks 7, 9, 10 and 11 of the analysis are rewritten to match (section 8.1).

No scientific claim is added, removed, or weakened by this revision. The scope (Scope B, three physical boxes
at three mesh steps plus the uniform-fill control arm), the 30-key manifest and its column set, the mapping
from manifest rows to solver specifications, the predicted-memory admission cap (`--max-gb 48`, frozen), the
aggregation, the paired quantities, the wording rules, the non-claims and the deviation policy are unchanged
from revision 2. The tag is `pairedB_rev3` and the output directory is new, so the retained revision 2 partial
output under `tools/host/mode_convergence/out/paired/pairedB/` is untouched by this revision and must never be
deleted.

This revision is self-contained. A reader who has not read revision 2, the revision 1 draft, the rulings or
the incident document can decide whether the acquisition is admissible from this document alone.

### Ruling conditions mapped to sections

| ruling condition / item | where implemented in this document |
| --- | --- |
| Condition A -- raw records become versioned evidence | 5.1-5.5, with `docs/design/paired_scopeB_retention_evidence.md` |
| Condition B -- source-tree integrity | 4.5 |
| Condition C -- control manifest fields normative | 3.1, 3.2, 3.3 |
| Condition D -- operational acceptance wording | 8.1-8.4 |
| Condition E -- restart and failure metadata | 6.2, 5.6-5.8, 9.3 |
| s2 -- predicted-memory gate refusal is not a runtime memory failure; actual RSS recorded; agreement between predicted and measured RSS not an acceptance requirement | 4.7, 9.1, 9.2 |
| s3 -- two controlled process sessions on one host | 4.1 |
| s3 -- block and incarnation semantics | 5.6-5.8, 6.2 |
| s5 -- thread-pinning assert | 4.3 |
| s5 -- environment mismatch invalidates the acquisition | 4.4 |
| s6 -- cost wording | 2.4, 2.5 |
| s8 -- implementation review and required test evidence | 13 |

## Changes from the draft

| # | draft (rev 1) | revisions 2 and 3 | reason |
| --- | --- | --- | --- |
| 1 | raw JSON records were treated as disposable run output; `.gitignore` excluded the whole `out/` tree | raw records ARE versioned evidence: the 60 successful records, both `meta.json` files and every attempt/failure artefact are committed to git, under a narrow `.gitignore` exception for only the two designated block directories and the anchor (section 5) | condition A |
| 2 | source provenance recorded the repository head only | source-tree integrity: clean-tracked-tree check at block start and end, per-file sha256 of the solver package and any loaded compiled extension, per-solve re-hash, end-to-end identity across both blocks, and comparison with the files on disk at analysis time (section 4.5) | condition B |
| 3 | control manifest fields `uniform_eps` and `guard` were implied by the control-arm description and reconstructed by the analysis | they are normative manifest columns, with an exhaustive deterministic mapping from manifest row to recorded `spec`, and a mandatory analysis check that the recorded `spec` matches the mapping (sections 3.1-3.3) | condition C |
| 4 | the analysis emitted per-configuration resolution verdicts (stable / resolved / unresolved) | three-way separation: mechanical acquisition completeness (PASS/FAIL), trend description with no threshold, and resolution interpretation deferred to a later TE review; the derived table carries NOT ASSESSED (sections 8.1-8.4) | condition D |
| 5 | a block was assumed to be a single uninterrupted process | a block is a logical acquisition session that may have more than one process incarnation; every launch, stop, restart and completion is recorded; records and attempts are immutable; a completed block is never resumed (sections 5.6-5.8, 6.2) | condition E, s3 |
| 6 | predicted-memory gate refusal and runtime memory failure were both reported as "memory failure" | the gate refusal (`predicted_gb > 48`, status `skipped_budget`) is a PREDICTED-MEMORY ADMISSION REFUSAL, distinct from a runtime memory failure (status `error`); actual peak RSS is recorded per attempted solve; agreement between predicted and measured RSS is not an acceptance requirement (sections 9.1, 9.2) | s2 |
| 7 | threads were to be recorded as environment metadata | the driver SETS the four thread variables to `1` in its own process environment before numpy or the runner is imported, and ASSERTS them at start and immediately before every solve; a violated assert is fatal (section 4.3) | s5 |
| 8 | environment differences between blocks were reported | environment mismatch between the two blocks invalidates the whole acquisition (section 4.4) | s5 |
| 9 | cost was quoted as a single ~50 h planning figure | the model total is 43.60 h per block and 87.2 h for both blocks; ~50 h survives only as a rough planning scenario; no completion ceiling is preregistered; the scope and the 48 GB cap are not changed if the run takes longer; actual elapsed time and peak RSS are recorded per key (sections 2.4, 2.5) | s6 |
| 10 | the two-process same-host structure was stated as a limitation in passing | it is the measurement object: the study measures paired-result variation between two controlled process sessions on one host; no cross-machine reproducibility claim is made (sections 4.1, 11) | s3 |
| 11 | the implementation was described as "to be written" | the three code artefacts are named and the required test evidence, including the fail-closed rejection list, is specified (section 13) | s8 |

## 1. Why this run exists

The mode-convergence campaign has measured, for several waveguide cross-sections and mesh steps, the
propagation-constant shift between two closure treatments (`open` and `pec_box`) at a fixed physical
configuration. Those single-session measurements are not sufficient to separate mesh refinement from
session-to-session variation: a single process run gives one number per closure per configuration, and the
difference between the two closures is the quantity of interest, while the variation associated with the
process session itself is not observable from one session.

Scope B addresses exactly that gap. Two controlled process sessions (blocks `s1` and `s2`) are run on one
host, in series, from an identical frozen source tree and an identical environment, over an identical
30-key block of physical and control configurations. In each block every configuration is measured under
both closure treatments, back to back, so the closure-paired difference

    Delta_beta_{s,c}(dx) := beta_{s,c,pec_box}(dx) - beta_{s,c,open}(dx)   [rad/m]

is available per session `s`, per configuration `c`, per mesh step `dx`, and the session difference

    S(c, dx) = Delta_beta_{s2,c}(dx) - Delta_beta_{s1,c}(dx)

is measured directly rather than inferred.

The purpose of the run is therefore a **measurement**, not a verdict: to produce the paired quantities
under controlled provenance so that a later review can say what the refinement behaviour is. The permitted
method statement, quoted from the governing ruling, is:

> The closure-paired session difference is measured directly. Session-associated variation cancels exactly
> in some tested pairs, but not in all. No common-mode cancellation is assumed in the resolution assessment.

The acceptance criterion inherited from the round-8 ruling, quoted verbatim:

> the acquisition passes as a complete paired-resolution evidence set only if every preregistered pair and
> provenance requirement is satisfied. It supports a stable empirical resolution assessment only where both
> sessions show a consistent refinement trend and the finest-step changes and session difference are
> reported. If the trend changes sign, grows, or differs materially between sessions, that configuration
> receives NOT YET ASSESSABLE, not a widened threshold.

This document preregisters the acquisition that must be executed for that evidence set to exist, and the
mechanical checks that decide whether the evidence set is complete.

## 2. Scope decision

### 2.1 The three physical boxes and the mesh steps

Scope B covers three physical cross-sections, each at three mesh steps, at fixed strip width, substrate
height and frequency:

| physical box (W x H) | dx steps (mm) | eps_r | strip_w_mm | sub_h_mm | f_ghz |
| --- | --- | --- | --- | --- | --- |
| 12.8 mm x 4.0 mm | 0.4, 0.2, 0.1333 | 4.4 | 3.2 | 1.6 | 6.0 |
| 6.4 mm x 8.8 mm | 0.4, 0.2, 0.1333 | 4.4 | 3.2 | 1.6 | 6.0 |
| 9.6 mm x 8.8 mm | 0.4, 0.2, 0.1333 | 4.4 | 3.2 | 1.6 | 6.0 |

Three boxes at three mesh steps give 9 physical configuration units; with the control arm of section 2.3
(6 further units) the block contains 15 configuration units. Each unit is measured under two closures
(`open`, `pec_box`) in each of two blocks: 15 x 2 x 2 = 60 records.

The choice of these three boxes was fixed by an earlier paired-gap sensitivity study (study reference
`196567c`), whose measured closure-gap changes at the coarsest step dx = 0.4 mm are:

| physical box (W x H) | paired-gap change at dx = 0.4 mm (rad/m) |
| --- | --- |
| 12.8 mm x 4.0 mm | +7.807443580531981e-11 |
| 6.4 mm x 8.8 mm | +1.0155076779483352e-10 |
| 9.6 mm x 8.8 mm | -1.9554136088117957e-10 |

The three boxes were retained because they bracket the behaviour of interest, including a box whose
coarsest-step closure gap change has the opposite sign to the other two. These numbers are restated here as
the documented basis of the scope decision; they are not part of the acquisition's derived quantities and
are not re-measured by it.

### 2.2 The eight excluded physical configurations

Eight physical configurations that appear elsewhere in the campaign record are excluded from Scope B. The
exclusion was decided before this acquisition and is restated here so that no excluded configuration is
mistaken for a missing record:

1. eps_r = 4.4, dx = 0.2 mm, H = 4.0 mm, W = 6.4 mm
2. eps_r = 4.4, dx = 0.2 mm, H = 4.0 mm, W = 12.8 mm
3. eps_r = 4.4, dx = 0.4 mm, H = 4.0 mm, W = 6.4 mm
4. eps_r = 4.4, dx = 0.4 mm, H = 4.0 mm, W = 9.6 mm
5. eps_r = 4.4, dx = 0.4 mm, H = 4.0 mm, W = 16 mm
6. eps_r = 4.4, dx = 0.4 mm, H = 4.0 mm, W = 19.2 mm
7. eps_r = 4.4, dx = 0.4 mm, H = 8.8 mm, W = 12.8 mm
8. eps_r = 4.4, dx = 0.4 mm, H = 8.8 mm, W = 19.2 mm

Excluded configurations receive no key in the Scope B manifest, are not solved by this acquisition, and are
not counted as missing. One of the eight, W = 12.8 mm x H = 4.0 mm at dx = 0.2 mm (item 2), already exists
in the campaign record as a by-product of the mesh ladder. It is reported as a datum where it is relevant
and is **not classified** by this acquisition: it is outside the Scope B key set and no derived quantity is
computed for it.

### 2.3 The control arm

The control arm fixes a single box (6.4 mm x 2.4 mm, strip_w_mm 3.2, sub_h_mm 1.6, f_ghz 6.0) and varies
the permittivity and the mesh step: eps_r in {1.0, 4.4} at each of dx in {0.4, 0.2, 0.1333} mm, giving 6
configuration units and 12 keys per block. The uniform-fill controls use the solver's uniform-fill
calibration path, in which the whole box is filled with the given permittivity (`uniform_eps`) and no
conductor guard is applied (`guard = false`). In the manifest these two properties are carried in the
normative columns `uniform_eps` and `guard` (section 3).

The eps_r = 1.0 uniform-fill control is the one that matters most for the interpretation of the physical
arm: an earlier single-session run produced an anomalous control closure gap of
6.575405109288113e-09 rad/m at eps_r = 1.0, dx = 0.1333 mm. That configuration is measured in both blocks
of this acquisition. The anomaly is re-measured under controlled provenance in both sessions and it is
**never** absorbed into a larger reported floor, threshold or error bar: whatever the two blocks show for
that key is reported as measured, and the anomalous value is not used to widen anything.

### 2.4 Cost

The predicted cost is produced by the campaign predictor (`predict()` in
`tools/host/mode_convergence/run_mode_convergence.py`, line 494): `predicted_gb = n_dof^2 * 16 * 6`
bytes and `predicted_wall_s = 28.90 * (n_dof / 1603)^3`. Per block (30 keys):

| component | keys | predicted wall time |
| --- | --- | --- |
| six physical dx = 0.1333 mm solves (W12.8/H4.0: 10757 s + 9910 s; W6.4/H8.8: 14559 s + 13364 s; W9.6/H8.8: 48818 s + 45762 s; open + pec_box) | 6 | 39.77 h |
| physical W9.6/H8.8 dx = 0.2 mm pair (4313 s + 3914 s) | 2 | 2.28 h |
| all twelve control solves | 12 | 0.32 h |
| remaining physical solves | 10 | remainder of the block total |
| **whole block** | **30** | **43.60 h** |

Both blocks together therefore have a predicted wall time of **87.2 h**. The largest predicted per-key
memory in the manifest is **32.586 GB**, against the frozen predicted-memory admission cap of
**48 GB** (`--max-gb 48`). The cap is an admission threshold on the prediction, not a physical memory
ceiling (section 4.7, 9.1).

Nothing in this document preregisters a completion ceiling. If the acquisition runs materially longer than
87.2 h, the scope, the key set and the 48 GB cap are unchanged: no key is dropped, no cap is raised and no
configuration is substituted because of elapsed time. Elapsed time and peak RSS are recorded per key
(section 6.3) so that the prediction can be compared with reality afterwards; the comparison is a record,
not an acceptance criterion.

### 2.5 Honesty about the cost model

The cost figures above are model output and their accuracy is not established at the sizes that dominate
this block. Three facts are stated here rather than left to be discovered later:

1. **Over-prediction on the two measured dx = 0.1333 mm records.** The only two dx = 0.1333 mm wall times
   that exist in the campaign record come from a control and a grid case: the eps_r = 1.0 uniform control
   (`open`) was predicted at 286.4 s and measured at 185.3 s; the grid case W = 6.4 mm x H = 4.0 mm,
   dx = 0.1333 mm (`open`) was predicted at 1349 s and measured at 729.6 s. The predictor over-predicted by
   a factor of roughly 1.55 to 1.85 on those two records.
2. **The memory model over-predicts by roughly a factor of three** on the records where it can be compared
   with measured peak RSS.
3. **The predictor has never been checked above n_dof ~ 6000**, which is below the n_dof of the largest
   keys in this block. Extrapolation error in either direction is possible. A stale comment at
   `tools/host/mode_convergence/run_mode_convergence.py` line 329 states that the two W = 6.4 mm x
   H = 8.8 mm dx = 0.1333 mm solves took "~20-28 h EACH"; the predictor puts those two solves at 4.04 h and
   3.71 h. The two sources disagree by a large factor and neither has been validated at that size.

Accordingly: the 87.2 h figure is the model total for both blocks and is reported as such; a rough planning
scenario of about 50 h may be quoted for convenience in planning discussions only, and it is not a
preregistered bound; no completion ceiling is preregistered; the acquisition's scope, keys and 48 GB cap do
not change if it runs longer; actual elapsed time and peak RSS are recorded per key.

## 3. Configuration list and manifest fields (condition C)

### 3.1 The manifest and its seventeen columns

The single source of truth for the Scope B key set is the manifest
`docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv` (30 rows, 17 columns,
sha256 `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab`, the same numbers carried in the
front matter of this document). Its columns, in order, are:

    arm, key, closure, box_w_mm, box_h_mm, dx_mm, eps_r, uniform_eps, guard,
    strip_w_mm, sub_h_mm, f_ghz, spec_hash, predicted_n_dof, predicted_gb,
    predicted_wall_s, existing_record_status

The 30 rows are:

- **18 physical rows** with `arm = scopeB_physical`, covering the 3 boxes x 3 mesh steps x 2 closures of
  section 2.1. For these rows the columns `uniform_eps` and `guard` are **empty**.
- **12 control rows** with the control arm of section 2.3: 1 box x 2 permittivities x 3 mesh steps x
  2 closures. For these rows `uniform_eps` carries the permittivity value as text (`1.0` or `4.4`, equal to
  the row's `eps_r`) and `guard` carries the text `false`.

Under condition C, `uniform_eps` and `guard` are **normative columns**, not implied properties. They are no
longer reconstructed from the control-arm description by the analysis; they are read from the manifest and
the recorded specification is required to agree with them (section 3.3). The `existing_record_status`
column records, informationally, what the earlier single-session campaign record contains for the key
(22 keys `ok`, 2 keys `skipped_budget`, 6 keys with no existing record; 72 record files on disk, 70 used,
2 skipped_budget). That column is **informational only**: this acquisition does not reuse, substitute or
compare against any prior record, and a prior record never stands in for a block record. The historical
baseline cannot serve as a controlled session block because it was not acquired under the provenance,
environment and retention rules of sections 4, 5 and 6.

### 3.2 Exhaustive deterministic mapping from a manifest row to a solver specification

The mapping below is exhaustive: it is defined for every manifest row, and it is defined by the row's
`arm` value alone. Let `make_spec()` be the specification constructor at
`tools/host/mode_convergence/run_mode_convergence.py` line 195, which returns exactly eight keys:

    closure, box_w_mm, box_h_mm, dx_mm, strip_w_mm, sub_h_mm, eps_r, f_ghz

**Physical row** (`arm = scopeB_physical`, `uniform_eps` and `guard` empty):

    spec = make_spec(closure, box_w_mm, box_h_mm, dx_mm)
    # i.e. spec carries exactly the eight keys above, with strip_w_mm, sub_h_mm,
    # eps_r and f_ghz taken from the manifest row, and NO 'uniform_eps' key
    # and NO 'guard' key.

**Control row** (any other `arm` value, i.e. the uniform-fill calibration cases):

    spec = make_spec(closure, box_w_mm, box_h_mm, dx_mm)
    spec['eps_r']        = float(uniform_eps)   # from the manifest column
    spec['uniform_eps']  = float(uniform_eps)   # from the manifest column
    spec['guard']        = False                # serialised as JSON false

This is exactly what `build_case_specs()` in `run_mode_convergence.py` builds for the uniform-fill
calibration cases, so the preregistered records are required to be the same specification objects the
campaign runner already produces. No other mapping, no default, and no "reasonable reconstruction" is
permitted. The record's key is derived by `case_key()` (line 223):
`{closure}__W{W}mm_H{H}mm_dx{dx}mm`, with the suffixes `__eps1_uniform` and `__eps4.4_uniform` for the
uniform-fill controls, and the manifest's `key` column is the authoritative string. The specification hash
is `spec_hash()` (line 234): `sha256(json.dumps(spec, sort_keys=True))[:16]` over the whole specification
including `closure`, so it covers the `uniform_eps` and `guard` fields of the control specifications.

### 3.3 Mandatory mapping check in the analysis

The analysis **must** verify the specification actually recorded in each record against the mapping of
section 3.2, before any derived quantity is computed. The check is:

- **control row**: `record['spec']['uniform_eps'] == float(row['uniform_eps'])`, AND
  `record['spec']['eps_r'] == float(row['uniform_eps'])`, AND
  `record['spec']['guard'] is False` (a JSON boolean `false`, not the string `"false"`, not `0`).
- **physical row**: the keys `uniform_eps` and `guard` are **ABSENT** from `record['spec']`.

A record whose specification deviates from this mapping is **unusable**; the analysis may not repair it,
may not re-derive the missing fields, and may not silently accept an undocumented reconstruction. Since
the mapping is deterministic, there is no permitted ambiguity to resolve.

In addition to the mapping check, every record must pass the following eight per-record checks. Failure of
any one of them makes the record unusable and therefore makes the corresponding pair incomplete:

1. the record's `key` equals the manifest `key` of the row it was matched to;
2. the record's `spec` matches the manifest row field by field (`closure`, `box_w_mm`, `box_h_mm`,
   `dx_mm`, `strip_w_mm`, `sub_h_mm`, `eps_r`, `f_ghz`), together with the mapping check above;
3. for a closure pair (the `open` and `pec_box` records of one configuration unit in one block), the two
   specifications are identical in every field **except** `closure`;
4. recomputing `sha256(json.dumps(record['spec'], sort_keys=True))[:16]` reproduces the manifest
   `spec_hash` for that row;
5. `record['status'] == 'ok'`;
6. `record['mode2d_dense_max'] == 1e9`;
7. `record['result']['n_dof'] == manifest predicted_n_dof` for that row;
8. the mapping check of this section (control fields present and correct; physical fields absent).

A key that is refused by the predicted-memory admission gate (`predicted_gb > 48`, status
`skipped_budget`) is not usable-ok, but it is a legitimate gated outcome (sections 8.1, 9.1) — checks 5 to 8
apply to solves that were attempted and claim success.

## 4. Session blocks, environment and provenance

### 4.1 Two blocks, one host, two processes

The acquisition consists of **two blocks**, `s1` and `s2`, each a separate operating-system process
session, run **in series** on **one host**. The two processes run on the same machine, against the same
frozen source tree, in the same environment, and over the same 30 keys in the same order. Under ruling s3
the permitted interpretation of the resulting numbers is, quoted verbatim:

> The study measures paired-result variation between two controlled process sessions on one host.

This is the measurement object of the study and it is what the session difference `S(c, dx)` describes.
No cross-machine reproducibility claim is made or supported: nothing in this acquisition or its analysis
licenses a statement about variation between hosts, machines, architectures or library builds other than
the one observed here.

Operational rules:

- The pair directory `tools/host/mode_convergence/out/paired/pairedB_rev3/` holds the write-once anchor
  `pair.json` (section 6.2.1) and one **fresh** output directory per block:
  `tools/host/mode_convergence/out/paired/pairedB_rev3/s1/` and
  `tools/host/mode_convergence/out/paired/pairedB_rev3/s2/`. Neither block directory may be reused from an
  earlier attempt or carried over from revision 2; a pre-existing non-empty block directory that is not a
  legitimate resumption of the same block under the same anchor (sections 5.6-5.8, 6.5) is a fatal error.
- `s2` may start only after `s1` has **COMPLETED**. Mechanically: the driver refuses to start `s2` unless
  `.../s1/meta.json` exists and records `completed = true` **and** the anchor `pair.json` is present with a
  sha256 equal to the `pair.sha256` recorded in `s1/meta.json` (section 4.7). A block whose `meta.json` records
  `completed = true` is never resumed and never re-run; re-running a completed block is a deviation
  (section 12).
- Within a block, keys are processed in manifest order, and the two closures of a configuration unit are
  solved **back to back** in that order, so that the closure pair of one unit is adjacent in time.
- Execution is strictly serial (`--jobs 1`): one solve at a time in one process, so that the per-key peak
  RSS measurement (section 6.3) is a property of that solve and not of concurrent work.
- The two session processes must not overlap in time. The driver refuses to start a session if any process
  declaring the same tag and block is live, and a block is only closed when its final incarnation has
  ended.

### 4.2 Environment recorded in the metadata

Each block's `meta.json` records the environment it ran in: `platform` (e.g.
`Linux-7.0.0-44-generic-x86_64-with-glibc2.39`), `python` (e.g. `3.12.3`), `numpy` (e.g. `1.26.4`),
`scipy` (e.g. `1.11.4`), `cpu_count` (e.g. `12`), together with the thread-pinning fields of section 4.3.
The environment observed in the round-7 acquisition is quoted as the expected shape of these fields; it is
not a preregistered requirement that the environment must equal the round-7 environment, because the
requirement is that the **two blocks of this acquisition** agree with each other (section 4.4).

### 4.3 Thread pinning: the driver sets and asserts (ruling s5)

The four thread-count variables

    OMP_NUM_THREADS, OPENBLAS_NUM_THREADS, MKL_NUM_THREADS, NUMEXPR_NUM_THREADS

are set to the string `'1'` **by the driver itself**, in its own process environment
(`os.environ[key] = '1'`), **before** numpy or the runner module is imported — that is, before any library
that reads these variables at import time is loaded. The driver then **asserts** (it does not merely
record) that all four are equal to `'1'`:

- at the **start** of the session, before the first solve, and
- **immediately before every solve** in the block.

A violated assert is **fatal**: the process fails closed, exits non-zero, and no record is written for the
key on whose behalf the check failed. It is not a warning and it is not something the analysis may forgive.
The operator may additionally pass the four variables on the command line as a second line of defence;
this is defence in depth only, and the driver's own set-and-assert remains the operative mechanism.

`meta.json` records `thread_env_set` (the four variables and the value `'1'` the driver set),
`thread_env_inherited` (the values seen in the environment before the driver set them, which is how an
operator's or a shell's different setting becomes visible), `thread_env_asserted` (`true`), and
`thread_assert_checks`: a list with one entry for the start check and one entry per solve, each carrying
`when` (`'start'` or `'pre_solve'`), `key` (the key about to be solved, or `null` for the start check),
`sequence` (a monotonically increasing counter), `ok` (boolean) and `values` (the observed values of the
four variables). Only entries with `ok = true` may appear in a completed block.

### 4.4 Environment admissibility (ruling s5)

The two blocks must **agree** on `platform`, `python`, `numpy`, `scipy`, `cpu_count`, on all four values of
`thread_env_set`, and on every recorded source hash (section 4.5). **Any** mismatch between `s1` and `s2` on
any of these fields **invalidates the whole acquisition**: no derived quantity from either block may be
reported under this preregistration, and the outcome is reported as an invalidated acquisition. A
mismatch is not repaired by re-running one block, by pooling, or by reporting both sets side by side.
The acquisition can be re-run only as a new, fully repeated two-block acquisition under a new authorisation.

### 4.5 Source-tree integrity (condition B; Policy B, the write-once anchor)

Because the two sessions must measure the same solver, source identity is a provenance requirement and is
checked mechanically. Revision 3 separates **four** quantities that revision 2 conflated:

(i) **`frozen_source_revision`**. The git revision recorded ONCE, in the anchor file `pair.json`, by the
first `--block s1` launch, before any solve: `git rev-parse HEAD` at that moment, a 40-character lowercase hex
string. Both blocks' `meta.json` carry a COPY of it. It is never recomputed, never re-stamped by a resume, and
is identical in `pair.json`, `s1/meta.json` and `s2/meta.json`.

(ii) **`incarnation_head`**. The git head at one particular launch of a block. It is recorded per incarnation
as `incarnations[i]["incarnation_head"]`, together with `commits_since_anchor` (the list of commits between
`frozen_source_revision` and that head, or null when it cannot be obtained). Different incarnations, and the
two blocks, may carry different `incarnation_head` values. These fields are **informational only**: no check
compares them for equality, and they neither admit nor condemn a block. `git rev-parse HEAD` is called for
this record and for nothing else.

(iii) **`source_hashes` and their flat expansion `file_hashes`**. The sha256 of the actual bytes that are
run, frozen in `pair.json` at pair creation and copied into both `meta.json`:

- the runner: `tools/host/mode_convergence/run_mode_convergence.py`;
- the driver: `tools/host/mode_convergence/run_paired_scopeB_rev3.py`;
- the analyser: `tools/host/mode_convergence/analyse_paired_scopeB_rev3.py`;
- the solver: `emfit/mode2d.py`, plus a per-file sha256 map (`package_files`) of every `.py` file under
  `emfit/`, plus a combined digest (`package_digest`) over that map;
- any compiled extension loaded at run time, or present under `build/cpp` when none was loaded, with its sha256.

`file_hashes` is the flat `{repo-relative path: sha256}` map over exactly those entries, sorted, and
`n_files` is its length. Which files were hashed is therefore recorded and auditable.

(iv) **`source_tree` clean flags**. `clean_tracked_start`, `clean_tracked_end`, `dirty_paths_start`,
`dirty_paths_end`, `hashes_start`, `hashes_end`, `match_start`, `match_end`, `per_case_recheck_ok`. At the
start of each launch the driver requires an empty `git status --porcelain --untracked-files=no`; a non-empty
result is **fatal** (dirty paths recorded, no solve, non-zero exit).

**The anchor, and the five verification points.** `pair.json` (section 6.2) is created by the first
`--block s1` launch and is write-once: every later launch (resume of `s1`, or `s2`) only reads it. There is no
way to obtain a new anchor except a fresh pair directory; a block directory that exists without an anchor is
a foreign or legacy pair and is refused, never adopted. Against the frozen manifest the driver verifies:

1. at **every launch**: `hash_sources()` now, flattened, must equal `pair["file_hashes"]` exactly (same key
   set, same values, and the same `package_digest`) — recorded as `source_tree.match_start`;
2. at **every launch**: each governing document recorded in `pair.json` must still hash to its recorded value;
3. **immediately before each solve**: the solver module, package digest and loaded extensions are re-hashed
   and compared to the FROZEN values in `pair.json` — recorded as `source_tree.per_case_recheck_ok`;
4. at **block end**: the launch-start comparison is repeated — recorded as `source_tree.match_end`;
5. at **analysis time**: every path in the frozen `file_hashes` and every recorded governing document is
   re-hashed on disk and compared to the recorded value (section 5.2, check 10).

**Fail closed.** Any violation of the above is fatal: the driver records the mismatching, missing or extra
paths in `meta.json`, writes no solve for the affected case, and exits non-zero; at analysis time a violation
fails the corresponding Level-1 check. There is no partial credit for "the same code path", no assumption that
a dirty path is irrelevant, and no override flag.

### 4.6 Freeze rules (Policy B)

**Commits anywhere in the repository are permitted between pair creation and the end of `s2`, except that no
protected path may change.** Protected paths are enumerated in section 4.8: the files covered by the frozen
source-hash manifest, and the governing documents (this preregistration, the manifest CSV, and the ruling
document if one was supplied). `repo_head` is **not** an admission criterion: the git head moves with every
commit, including documentation-only commits, and is recorded only per incarnation as `incarnation_head`
(informational). A resumed block never re-stamps the frozen revision: `frozen_source_revision`, `source_hashes`
and `file_hashes` are copied from `pair.json` into every new incarnation's metadata unchanged.

The driver and the analyser must be committed and their hashes frozen in `pair.json` **before** `s1` begins;
the analyser is frozen before the acquisition starts so that it cannot be tuned to the results. Any change to
a protected path, at any of the five verification points of section 4.5, is a failed acquisition.

### 4.7 Driver interface, restartability, and the predicted-memory gate

    python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py --block s1 --max-gb 48 [--ruling PATH]
    python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py --block s2 --max-gb 48

`--paired-dir` selects the pair directory (default `tools/host/mode_convergence/out/paired/pairedB_rev3`);
`--jobs` must be 1 (the acquisition is strictly serial); `--ruling` is optional and, when given, the path and
sha256 of that document are recorded in `pair.json` and re-hashed at every later verification point.

The driver reads the manifest, builds the 30 keys in manifest order, sets and asserts the thread variables
(4.3), performs the launch verification of section 4.5 (creating the anchor on a first `s1` launch), and then
solves key by key, serial, writing `cases/<key>.json`, `attempts/<key>.attempt<n>.json` and updating
`meta.json` after each key. Before each solve it applies the predicted-memory admission gate: if the key's
`predicted_gb` (a manifest column) exceeds the frozen `--max-gb` value of 48, the key is **gated** — the driver
writes a `skipped_budget` record and does not attempt the solve. The gate is a **predicted-memory admission
threshold**, not a physical memory ceiling (section 9.1). `--max-gb 48` is frozen for this acquisition and is
never raised after a failure.

Restartability: a block that has not completed may be resumed by launching the driver again for the same
block. The new launch adds a new **incarnation** to `meta.json` (section 6.2), skips keys already usable, and
never rewrites existing records or attempts. A block that has completed is never resumed. `s2` refuses to
start unless `s1`'s `meta.json` records `completed = true` and its `pair.sha256` equals the sha256 of
`pair.json`.

### 4.8 Protected paths

A protected path is any file whose change invalidates the acquisition:

- the runner `tools/host/mode_convergence/run_mode_convergence.py`;
- the driver `tools/host/mode_convergence/run_paired_scopeB_rev3.py`;
- the analyser `tools/host/mode_convergence/analyse_paired_scopeB_rev3.py`;
- the solver: `emfit/mode2d.py` and every `.py` file under `emfit/`;
- any compiled extension under `build/cpp` (`.so`) loaded at run time, or present when none was loaded;
- the governing documents: this preregistration, the manifest CSV, and the ruling document if `--ruling`
  was supplied.

The binding list is not this enumeration but the anchor itself: `pair["file_hashes"]` (file by file) and
`pair["governing_docs"]`. Revision 2 measured 62 protected source files (4 named files + 57 package files +
1 extension); the anchor records the actual list and its length `n_files`. Nothing else in the repository is
protected: documentation, notes, and other campaigns' files may change freely, and such commits change
`incarnation_head` only.

## 5. Retention: raw records are versioned evidence (condition A)

### 5.1 What must be retained

The raw record files **are** versioned evidence for this acquisition, not disposable run output. The
following must exist on disk and be **committed to git**: the 60 successful raw JSON records (30 per block,
or fewer only where a key is gated or failed, in which case the corresponding gated/failed record is
retained instead), the anchor `pair.json`, both `meta.json` files, and **every** attempt and failure artefact. They live under

    tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json
    tools/host/mode_convergence/out/paired/pairedB_rev3/s1/
    tools/host/mode_convergence/out/paired/pairedB_rev3/s2/

with the layout:

    pair.json                                the write-once anchor (section 6.2.1)
    <block>/meta.json                        one object per block (section 6.2.2)
    <block>/cases/<key>.json                 the retained record for <key> (section 6.3)
    <block>/attempts/<key>.attempt<n>.json   every attempt, immutable, 1-based n

### 5.2 The .gitignore exception

The `.gitignore` that excluded the `out/` tree previously excluded these records as well. The exception that
makes the revision 2 output trackable -- a chain re-including only `out/paired/pairedB/s1/` and
`out/paired/pairedB/s2/` -- is retained unchanged together with its record,
`docs/design/paired_scopeB_retention_evidence.md` (151 lines, sha256
`5b76604b2ca652cb3042fb2ba8b7880a3e2d9a203e2f7bde98951e151a01ee95`), which quotes the eight pattern lines of
that chain verbatim.

For revision 3 the same chain is extended by five pattern lines (below a one-line comment), placed in the
`.gitignore` immediately after the revision 2 chain, so that exactly the anchor and the two revision 3 block
directories become trackable and nothing else under `out/` does:

    !tools/host/mode_convergence/out/paired/pairedB_rev3/
    tools/host/mode_convergence/out/paired/pairedB_rev3/*
    !tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json
    !tools/host/mode_convergence/out/paired/pairedB_rev3/s1/
    !tools/host/mode_convergence/out/paired/pairedB_rev3/s2/

The rule `.../pairedB_rev3/*` re-excludes every child of the pair directory other than the ones re-included
below it -- so a stray `s3/` or any other file in the pair directory stays ignored -- and it does not reach
below a re-included block directory, so `s1/meta.json`, `s1/cases/*`, `s1/attempts/*`, and the same under
`s2/`, are trackable. The retained revision 2 output under `out/paired/pairedB/` stays trackable exactly as
before, and nothing else under `out/` becomes trackable.

A `git check-ignore` run is **not** offered as evidence here: the tool surface available to this session
exposes no ignored-file query (neither `git check-ignore` nor `git status --ignored`), and the executor
container has no git binary. What is offered instead is the committed `.gitignore` with the pattern chain
quoted verbatim above -- the revision 2 chain that was verified in use, extended by five lines of the same
form. Confirming the chain on the host with `git check-ignore` before `s1` is launched is requested as
prerequisite P-1 (section 13).

### 5.3 What the committed evidence must contain

The committed evidence must contain the **actual record bytes** (or a content-preserving archive of them)
**plus their hashes**. Hashes alone are not sufficient; an archive is permitted only if it reproduces the
record bytes exactly. The `records` and `attempts` maps in `meta.json` give the sha256 of every artefact
(section 6.2), and the analysis recomputes the sha256 of the committed file and requires equality.

### 5.4 Missing or mismatched artefact

A retained artefact that is **missing**, or whose recomputed sha256 differs from the sha256 recorded in
`meta.json`, is a **FAILED acquisition** (section 8.1). It is not repaired by re-solving the key, and a
missing record is never replaced by an equivalent number from elsewhere.

### 5.5 Immutability after a block ends

No record or attempt file may be deleted or overwritten after a block ends. Editing a retained record to
correct a value is forbidden: a corrected value would be a new measurement and therefore a new acquisition.

### 5.6 A block is a logical session with incarnations (ruling s3)

A **block** is a logical acquisition session identified by the tag `pairedB_rev3` and the block name `s1` or
`s2`. A block may consist of **more than one process incarnation** (a process run that was interrupted and
then restarted, for instance). The block's identity and its original `started` timestamp belong to the
block, not to a process: they are set by incarnation 1 and are **never silently reset** by a later
incarnation.

### 5.7 What is recorded on every launch, stop, restart, completion

Every launch of the driver for a block writes a new entry into `meta.json`'s `incarnations` list, with its
own 1-based `incarnation` number, `pid`, `argv`, `started`, and (on exit) `ended` and `outcome`. Every stop
is recorded as the ending of that incarnation with its outcome (`completed`, `interrupted`, `aborted`, or
`in_progress` while it is live). A restart is recorded as the end of the earlier incarnation plus the
creation of the new one. Completion is recorded as `completed = true` with `completed_at`. There is no
silent restart: an incarnation that never appears in `incarnations` makes the metadata inconsistent and
fails the acquisition.

### 5.8 No earlier result is replaced; a completed block is never resumed

An earlier record is never replaced by a later one. Keys already usable when an incarnation starts are
skipped, not re-solved. A block whose `meta.json` records `completed = true` **must not be resumed**;
re-running a completed block is a deviation (section 12). An interrupted incarnation writes nothing to the
attempts of keys it did not finish (section 6.5).

## 6. Metadata and record schema (normative; condition E)

### 6.1 General

Each block has **one** `meta.json`: a single JSON object, written with `indent=1` and `sort_keys=True`. The
driver writes it (updating it as the block proceeds); the analyser checks it field by field. Any field
listed as required below that is absent, of the wrong type, or inconsistent with the records is a failed
acquisition.

### 6.2 pair.json (the write-once anchor) and the meta.json schema

#### 6.2.1 pair.json -- the anchor

`pair.json` sits in the pair directory, beside the two block directories, at
`tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json`. It is created by the first `--block s1`
launch, before any solve, with `indent=1` and `sort_keys=True`. From then on it is **write-once**: a resume of
`s1` and the `s2` launch only read and re-verify it (section 4.5). It has exactly **nine** keys:

    schema                   "pairedB_rev3_pair_v1"
    tag                      "pairedB_rev3"
    policy                   "B"
    created_utc              ISO8601 UTC timestamp of pair creation
    frozen_source_revision   git rev-parse HEAD at pair creation (40-character lowercase hex)
    governing_docs           { prereg   { path, sha256 },
                               manifest { path, sha256, rows },
                               ruling   { path, sha256 } }      ruling is null when --ruling was not given
    source_hashes            { runner   { path, sha256 },
                               driver   { path, sha256 },
                               analyser { path, sha256 },
                               solver   { module "emfit.mode2d",
                                          file "emfit/mode2d.py",
                                          sha256,
                                          package_files { relpath: sha256 },
                                          package_digest,
                                          compiled_extensions { relpath: sha256 } } }
    file_hashes              { repo-relative path: sha256 }   flat, sorted; the frozen manifest
    n_files                  int; the number of entries in file_hashes

Creation preconditions, enforced by the driver on the first `s1` launch: the pair directory does not yet hold
a `pair.json`; the tracked tree is clean (`git status --porcelain --untracked-files=no` empty, section 4.5);
this preregistration and the manifest CSV exist and are hashed into the anchor; `--ruling`, if given, names
an existing file that is hashed into the anchor, and if it is not given `governing_docs.ruling` is `null`.
`frozen_source_revision` is the `git rev-parse HEAD` of that moment; `source_hashes` is `hash_sources()` and
`file_hashes` is its flat expansion; the driver cross-checks that the two agree
(`flat_file_hashes(source_hashes) == file_hashes`) and that `n_files == len(file_hashes)`.

Validation on every later launch, before anything else happens: `schema`, `tag` and `policy` equal the three
constants above; all nine keys are present; `file_hashes` has `n_files` entries and equals
`flat_file_hashes(source_hashes)`; every governing document recorded in the anchor still hashes to its
recorded sha256; `file_hashes` equals the launch's own `hash_sources()` flat expansion. **Any** failure is
FATAL -- no solve, no record, non-zero exit. A block directory that exists without an anchor is never
adopted, and there is no way to obtain a new anchor except a fresh pair directory. `s2` additionally requires
that `s1/meta.json[pair][sha256]` equals the sha256 of `pair.json` as it is on disk (section 4.7).

#### 6.2.2 meta.json

Each block has **one** `meta.json`: a single JSON object, written with `indent=1` and `sort_keys=True`. The
driver writes it (updating it as the block proceeds); the analyser checks it field by field. Any field
listed as required below that is absent, of the wrong type, or inconsistent with the records is a failed
acquisition. It has exactly **25** keys:

    schema                  "pairedB_rev3_meta_v1"
    tag                     "pairedB_rev3"
    block                   "s1" | "s2"
    out_dir                 repo-relative path of the block directory
    keys                    the 30 manifest keys, in manifest order
    manifest                { path, sha256, rows }      COPIED from the anchor
    prereg                  { path, sha256 }            COPIED from the anchor
    ruling                  { path, sha256 } | null     COPIED from the anchor
    pair                    { path, sha256 }            the anchor file, and its sha256
    policy                  "B"                         COPIED from the anchor
    frozen_source_revision  COPIED from the anchor; never recomputed, never re-stamped
    source_hashes           COPIED from the anchor
    file_hashes             COPIED from the anchor
    source_tree             { clean_tracked_start bool,
                              clean_tracked_end bool,
                              dirty_paths_start [],
                              dirty_paths_end [],
                              hashes_start {}          the full source_hashes object
                              hashes_end {}            the full source_hashes object
                              match_start { ok, mismatching [], missing [], extra [],
                                            package_digest_ok bool }
                              match_end   { same shape as match_start }
                              per_case_recheck_ok bool }
    env                     { platform, python, numpy, scipy, cpu_count,
                              thread_env_set {},
                              thread_env_inherited {},
                              thread_env_asserted true,
                              thread_assert_checks [ { when "start"|"pre_solve",
                                                        key str|null,
                                                        sequence int,
                                                        ok bool,
                                                        values {} } ] }
    max_gb                  48.0
    gate                    { kind "predicted_memory_admission_threshold",
                              note "not a physical memory ceiling" }
    started                 ISO8601 UTC, set by incarnation 1, NEVER reset
    ended                   ISO8601 UTC or null
    completed               bool
    completed_at            ISO8601 UTC or null
    incarnations            [ { incarnation      (1-based int),
                                incarnation_head git rev-parse HEAD at this launch (informational),
                                pid, argv [],
                                started, ended (or null),
                                outcome "completed"|"interrupted"|"in_progress"|"aborted",
                                keys_ok [], keys_gated [], keys_skipped [],
                                commits_since_anchor [] | null } ]
    attempts                { key: [ { attempt (1-based int), incarnation,
                                       status "ok"|"error"|"skipped_budget",
                                       file "attempts/<key>.attempt<n>.json",
                                       sha256, timestamp } ] }
    records                 { key: { file "cases/<key>.json", sha256, status, attempt } }
    failures                [ { key, attempt, file, sha256, status,
                                note (truncated), timestamp } ]

There is **no** top-level git-head field in a revision 3 `meta.json`: the revision 2 key `repo_head` MUST NOT
exist, and a `meta.json` that carries it fails Level-1 check 11 (section 8.1). The git head of a launch
appears only as `incarnations[i]["incarnation_head"]`, with `commits_since_anchor` beside it; both are
informational (section 4.5(ii)). The frozen fields -- `policy`, `frozen_source_revision`, `source_hashes`,
`file_hashes`, `manifest`, `prereg`, `ruling` and `pair` -- are copies of the anchor values and are never
recomputed by a resume (section 4.6).

### 6.3 Record schema (cases/<key>.json and attempts/<key>.attempt<n>.json)

A record is the same object the existing campaign runner writes for an `ok` case: `key`, `spec`,
`spec_hash`, `status`, `result` (a dict carrying `beta`, `beta_sq`, `eps_eff`, `residual`, `k0`, `chosen`,
`n_candidates`, `curl_abs`, `n_dof`, `n_pec`, `n_edges`, `n_nodes`, `ny`, `nz`, `hs_m`, `ws_m`, `y0_m`,
`eps_weighted`, `gap_rel` and the `qf_*` quality fields), `wall_s`, `predicted_n_dof`, `predicted_gb`,
`predicted_wall_s`, `rss_mb_highwater`, `mode2d_dense_max` (1e9), `note`, `timestamp` — plus, in this
acquisition, `block` and `attempt`.

`rss_mb_highwater` is the process peak resident set size (`ru_maxrss`) recorded for the solve. It is a
deliberately conservative, monotonic high-water label: it never decreases within a process, so in a serial
process it may over-state the peak of a later solve. It is a record, not an acceptance quantity (9.2).

### 6.4 Attempts, the retained record, and retries

Every attempt is preserved as `attempts/<key>.attempt<n>.json` and is immutable.
`cases/<key>.json` is the **retained** record for that key: the latest successful attempt, or the gate
refusal record if the key was gated. A successful retry must **not** erase the failed attempt — the earlier
attempt file stays, and the `attempts` map and `failures` list identify both the retained record and every
failure artefact by sha256. At most **2 attempts per key per block** (at most one retry) are permitted
in-block; each is recorded. A key whose retry also fails keeps its failed record and is reported **MISSING**
by the analysis (section 9.3).

### 6.5 Restart and interrupted-incarnation rules (condition E)

- A new incarnation that finds an entry in `incarnations` with `ended = null` marks that entry
  `outcome = "interrupted"` and touches **nothing else** — not `started`, not `records`, not `attempts`.
- An interrupted incarnation writes nothing to the attempts of keys it did not finish: a key with no
  attempt file was not attempted.
- Statuses are never deleted or downgraded: a recorded `error` stays `error`, a recorded `skipped_budget`
  stays `skipped_budget`.
- Every failure is carried in the `failures` list with its file, sha256, status, truncated note and
  timestamp, so that no failure can be dropped from the report.
- A new incarnation never re-stamps frozen provenance: `policy`, `frozen_source_revision`,
  `source_hashes`, `file_hashes`, `manifest`, `prereg`, `ruling` and `pair.sha256` are copied from
  `pair.json` into the new incarnation's metadata unchanged. `incarnation_head` and `commits_since_anchor`
  are the only provenance fields that differ between incarnations (and between blocks), and they are
  **informational only**: no check compares them for equality, and they neither admit nor condemn a block
  (section 4.5(ii)).
- A launch whose `pair.sha256` disagrees with the sha256 of `pair.json` on disk, or whose computed
  `file_hashes` disagrees with the anchor, is **FATAL**: the driver exits non-zero before solving anything.
  In particular the `s2` gate requires `s1/meta.json` to record `completed = true` **and** a `pair.sha256`
  equal to that of the on-disk anchor (section 4.7).

## 7. The paired quantities

For session `s` in {s1, s2}, configuration `c` (one of the 15 units), closure `cl` in {open, pec_box} and
mesh step `dx` in {0.4, 0.2, 0.1333} mm, let `beta_{s,c,cl}(dx)` be the raw propagation constant recorded in
the block record. Then:

    Delta_beta_{s,c}(dx) := beta_{s,c,pec_box}(dx) - beta_{s,c,open}(dx)   [rad/m]
    M_{s,1}(c)           := Delta_beta_{s,c}(0.2)    - Delta_beta_{s,c}(0.4)
    M_{s,2}(c)           := Delta_beta_{s,c}(0.1333) - Delta_beta_{s,c}(0.2)
    S(c, dx)             := Delta_beta_{s2,c}(dx)    - Delta_beta_{s1,c}(dx)

There is **no extrapolation, no fit and no boundary correction**. Each derived number is reported next to
the four raw betas it is computed from (the two closures of each of the two mesh steps involved), so that
every derived value is checkable by hand from the raw records. The dx values are the manifest's `dx_mm`
values, with the finest step written as 0.1333 mm. No quantity is computed for a configuration whose
records are not usable; it is reported as NOT DETERMINED.

## 8. Reporting, measurement-object separation, and acceptance wording (condition D)

### 8.1 Level 1: acquisition completeness (mechanical)

Acquisition completeness is determined **mechanically** by the record, pairing, provenance and retention
checks, and is reported as **PASS** or **FAIL** with no judgement attached. The checks are:

1. every key matches a manifest key, and the record's `spec` and `spec_hash` match the manifest row,
   including the `uniform_eps` / `guard` mapping of section 3.3;
2. each retained file's recomputed sha256 equals the sha256 recorded in `meta.json`;
3. every artefact named in `attempts` (and every entry in `failures`) exists on disk;
4. each record's `timestamp` lies inside the window of its incarnation and of its block;
5. `mode2d_dense_max == 1e9`;
6. `result['n_dof']` equals the manifest `predicted_n_dof`;
7. **pair closure**: pair.json anchor valid; both blocks exist and are bound to the same anchor; governing
   docs equal; both closures usable and specs agree outside `closure`;
8. both blocks record `completed = true`;
9. **cross-block frozen identity**: frozen_source_revision, source_hashes, file_hashes, policy, source_tree
   match flags and env identical across the blocks and the pair anchor (incarnation_heads informational
   only);
10. **on-disk identity now**: every file in the pair anchor's file_hashes re-hashed on disk; governing docs
    (prereg, manifest, ruling) re-hashed; both blocks' file_hashes equal the on-disk values;
11. **per-block structural + admission consistency** (rev3 schema/tag/keys, no repo_head, anchor equality,
    incarnation records, gate, attempts, records).

An unusable anchor -- `pair.json` missing, unreadable, of the wrong schema, tag or policy, or failing its own
checks -- fails checks 7, 9, 10 and 11 **each**: check 7 because the anchor is not valid, checks 9 and 10
because the identity cannot be established without it, and check 11 with the single detail `anchor equality
not evaluable: pair anchor unusable (<first problem>)`. A `meta.json` that carries a top-level `repo_head`
key fails check 11. Checks 1-6 and 8 are unchanged from revision 2 and do not consult the anchor.

### 8.2 Level 2: trend description (no threshold)

The report describes, per configuration and per session **separately**: the signs and magnitudes of
`M_{s,1}` and `M_{s,2}`; whether the two step signs agree within a session; whether `|M_{s,2}|` is smaller
or larger than `|M_{s,1}|`; and `S(c, dx)` at each dx. **No numerical materiality threshold is defined or
invented**, and no value is compared to a number.

### 8.3 Level 3: resolution interpretation is deferred to the TE

The acquisition produces **no** automated stable-resolution, resolved or unresolved verdict. Resolution
interpretation is deferred to a later TE review. Every configuration's resolution status in the derived
table reads **NOT ASSESSED (deferred to TE review)**. A configuration whose description shows a sign
change, a growing final step, or a cross-session discrepancy is flagged in the description columns and
remains **NOT YET ASSESSABLE** pending that review, in accordance with the round-8 criterion quoted in
section 1.

### 8.4 Prohibitions

Never widen a threshold, never suppress an adverse result, never substitute a value, and never report a
derived quantity without its raw inputs.

## 9. Missing, failed and mismatched records

### 9.1 Gate refusal is not a memory failure (ruling s2)

A key refused by the predicted-memory admission gate (`predicted_gb > 48`, status `skipped_budget`) is a
**PREDICTED-MEMORY ADMISSION REFUSAL** and is reported as **missing-by-gate**. It is **not** a runtime
memory failure, and it is not reported as one.

### 9.2 Runtime failures and actual RSS (ruling s2)

A real runtime failure (an exception, a `MemoryError`, a kill) has status `error` and is reported as such.
The actual peak RSS is recorded for every attempted solve (`rss_mb_highwater`, a documented monotonic
high-water label, section 6.3). **Agreement between predicted and measured RSS is NOT an acceptance
requirement**, in either direction. The cap of 48 is frozen and is **never raised** after a failure.

### 9.3 Definitions and handling

- **usable**: a record that passes all checks of sections 3.3 and 8.1.
- **complete**: a closure pair in which both records are usable.
- **admissible**: an acquisition in which both blocks completed, environment and source hashes agree across
  blocks and with the files on disk, and no retention or provenance check failed.
- **unit**: one of the 15 configuration units; **ladder**: the three mesh steps of one unit.
- A failed or gated solve is reported with its status; a missing record yields **NOT DETERMINED**, never a
  substitute value.
- A mismatched record is unusable; the mismatch is reported.
- A key is never re-solved to obtain a better-looking value.
- An environment mismatch invalidates the whole acquisition (section 4.4).
- Not-determined stays not determined; any abort is a recorded outcome, not a silent gap.

## 10. Wording

Wording that **may** appear: "the study measures paired-result variation between two controlled process
sessions on one host"; the closure-paired difference and its raw inputs; the signs and magnitudes of
`M_{s,1}`, `M_{s,2}` and `S(c, dx)`; NOT ASSESSED; NOT YET ASSESSABLE; NOT DETERMINED; missing-by-gate; the
mechanical PASS/FAIL of acquisition completeness.

Wording that **may not** appear: "No closure difference resolved above the stated identity-resolution
threshold at this configuration"; "A closure difference is resolved above the stated identity-resolution
threshold at this configuration"; and "not resolved above the measured paired mesh/session variation". No
phrase asserting that a difference is or is not resolved against a threshold, and no claim of
cross-machine reproducibility.

## 11. What is not claimed

This acquisition does not claim: (1) that any configuration has reached a stable empirical resolution;
(2) that a closure difference is resolved or unresolved; (3) any threshold comparison; (4) any extrapolated
or fitted limit; (5) any boundary correction; (6) any physical-memory bound from the predicted-memory gate;
(7) any aggregation across sessions beyond the defined difference `S(c, dx)`; (8) that prior single-session
records are evidence for this assessment; (9) that the cost model is validated; and (10) **no
cross-machine reproducibility claim**.

## 12. Deviation policy

Any deviation from this document is a recorded outcome, reported with the acquisition: a re-run of a
completed block, a raised cap, a dropped or substituted key, a re-solve for a different value, an edit to a
retained record, a change to the driver, analyser, runner or solver in the frozen paths, or a restart that
is not recorded in `incarnations`. A deviated acquisition is reported as deviated and may be re-run only as
a new acquisition under a new authorisation; it is not repaired in place.

## 13. Implementation status and required test evidence (ruling s8)

Four code artefacts implement this document: the driver
`tools/host/mode_convergence/run_paired_scopeB_rev3.py`, the analyser
`tools/host/mode_convergence/analyse_paired_scopeB_rev3.py`, and their tests
`tools/host/mode_convergence/tests/test_paired_scopeB_rev3_driver.py` and
`tools/host/mode_convergence/tests/test_paired_scopeB_rev3.py`. The revision 2 artefacts
(`run_paired_scopeB.py`, `analyse_paired_scopeB.py`) and their tests are retained unmodified in git as the
implementation of the superseded preregistration. The driver and the analyser must be **committed and hashed
before `s1` begins** (section 4.6); the anchor records their sha256 (section 6.2.1).

The driver tests carry over the fail-closed refusal list of the governing ruling unchanged: manifest matching
including the `uniform_eps` / `guard` mapping; paired closure validation; provenance; retention; retry
recording; restart handling; and fail-closed handling of a missing record, a mismatched spec, an invalid
timestamp, a source change, a hash mismatch, an environment mismatch, a mismatched record hash, and a
gated-but-within-cap inconsistency.

The analyser tests in `test_paired_scopeB_rev3.py` are required to demonstrate, on a synthetic pair built in
a temporary directory, the cases T1-T15 below; in each case marked FAILS the named Level-1 checks fail and
the analysis reports the acquisition as not admissible:

  T1  the first `s1` launch creates `pair.json` with exactly nine keys; a resume leaves it byte-identical;
      a new commit between launches does not change `frozen_source_revision`
  T2  a resume after a new commit: the frozen fields are identical, the new `incarnation_head` equals the new
      HEAD, and no top-level git-head key exists in `meta.json`
  T3  a protected source file changed between launches -> the launch is refused
  T4  a package file added or removed -> refused, with the extra / missing path recorded
  T5  `s1/meta.json` present without an anchor -> refused
  T6  `s2` launched with no anchor -> refused
  T7  anchor `schema`, `tag` or `policy` wrong -> refused
  T8  a governing document edited after pair creation -> refused
  T9  the two blocks carry different `incarnation_head` -> check 9 PASSES and the heads are reported
  T10 different `frozen_source_revision` -> check 9 FAILS
  T11 different `source_hashes` / `file_hashes` -> check 9 FAILS
  T12 a `repo_head` key in `meta.json` -> check 11 FAILS
  T13 `pair.json` missing, of the wrong schema, or rewritten after the blocks -> check 7 FAILS (and, for a
      missing anchor, checks 9, 10 and 11 fail as well)
  T14 a protected file changed on disk at analysis time -> check 10 FAILS
  T15 the synthetic happy path -> all eleven checks PASS

As implemented and tested on 2026-12-17 the 42 revision 3 tests pass (31 driver tests, 11 analyser tests) and
the 64 revision 2 tests continue to pass unchanged. **No run is authorised yet**: a separate launch
authorisation from the TE is required after review of this revision and of the implementation. One host-side
confirmation is requested before `s1` is launched -- prerequisite P-1, section 5.2: that `git check-ignore`
reports the anchor and the two block directories as not ignored and every other path under `out/` as
ignored, the pattern chain not being exercisable from the session that wrote it.

## 14. Points put to the TE

Four points are put to the TE for the review of this revision:

1. **Adoption of Policy B** (section 4.6): commits anywhere in the repository are permitted during the
   acquisition except on the protected paths of section 4.8; the frozen source revision of the anchor, not
   the launch head, is the provenance of record, and the launch head is recorded per incarnation as
   `incarnation_head`, informational only.
2. **The ruling document is optional**: if `--ruling PATH` is given to the first `s1` launch, its path and
   sha256 are recorded in `pair.json` and re-verified at every verification point of section 4.5; if it is
   not given, `governing_docs.ruling` is `null` and `meta.json`'s `ruling` is `null`. The governing ruling
   and the incident ruling are named in the header of this document either way.
3. **A fresh pair directory is required**: revision 3 writes into
   `tools/host/mode_convergence/out/paired/pairedB_rev3/` (the anchor and both blocks). The retained
   revision 2 partial output under `tools/host/mode_convergence/out/paired/pairedB/` is untouched by this
   revision and is never deleted, moved or adopted.
4. **Solver execution has NOT been started.** No `s1` and no `s2` launch has been made under this document;
   a separate launch authorisation from the TE is required.

The drop scope, the 48 GB predicted-memory cap, the output layout (now with the anchor `pair.json`), the
aggregation, and the same-host two-session structure are **SETTLED** by the governing ruling and by the
incident ruling of 2026-12-16 and are not reopened here.

## Revision history

- **Rev 1** — `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md`: submitted draft;
  reviewed by the TE and returned for correction with conditions A-E (retention, source-tree integrity,
  control manifest fields, acceptance wording, restart/failure metadata) plus rulings s2, s3, s5, s6, s8.
  Retained unmodified in git as the submitted draft.
- **Rev 2** — `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md`: corrected successor implementing conditions A-E and the s2/s3/s5/s6/s8 rulings;
  submitted for TE review; superseded by revision 3 after the `pairedB` incident of 2026-12-16.
- **Rev 3** — `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.md`: corrected
  successor to revision 2. The revision 2 acquisition `pairedB` was aborted and ruled **NOT ADMISSIBLE** by
  the TE on 2026-12-16 (`docs/design/paired_scopeB_incident_2026_12_16.md`, section 12): the revision 2
  driver re-read `git rev-parse HEAD` on every launch and stored it in `meta.json`, so a resume -- and the
  start of `s2` -- re-stamped the recorded head; the two blocks recorded different heads while all 62
  recorded source hashes were identical. Revision 3 makes three changes, all provenance, none scientific:
  (a) a write-once anchor `pair.json` recording `frozen_source_revision`, the governing documents,
  `source_hashes` and `file_hashes`, created by the first `s1` launch and only ever read afterwards;
  (b) the per-launch git head is recorded only per incarnation as `incarnation_head` (with
  `commits_since_anchor`) and is informational, and no top-level git-head key exists in `meta.json`;
  (c) Policy B (section 4.6) and the rewritten Level-1 checks 7, 9, 10 and 11 (section 8.1). No solve has
  been launched under revision 3.
