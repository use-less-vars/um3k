# Preregistration: paired two-session acquisition, Scope B (revision 2, corrected successor)

**REVISION 2 (CORRECTED SUCCESSOR) -- SUBMITTED FOR FINAL TE REVIEW; NOT AUTHORISED. No solve may be launched under this document until the TE has reviewed it and issued a separate launch authorisation.**

| field | value |
| --- | --- |
| document | `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md` (revision 2) |
| date | 2026-12-15 |
| branch | `ui/revive` |
| status | submitted for final TE review; acquisition NOT AUTHORISED |
| governing ruling | `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md`, 2026-12-15, BINDING, sha256 `74261d2fdb8ccb44bd934d671868d3b459d6932040cb59bdee1a66b0ba42c9c2` |
| inherited ruling | `docs/design/te_ruling_2026_12_15_repeatability_round8.md`, 2026-12-15, BINDING, sha256 `b2bc3c0aee4135cc92caaf04974bd190c5c2fb780003a356cb97180228485361` |
| superseded document | `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md` (revision 1 draft; retained unmodified in git as the submitted draft) |
| configuration manifest | `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv`, 30 rows, 17 columns, sha256 `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab` |
| retention evidence | `docs/design/paired_scopeB_retention_evidence.md`, 151 lines, sha256 `5b76604b2ca652cb3042fb2ba8b7880a3e2d9a203e2f7bde98951e151a01ee95` |
| scope | Scope B; 30 keys per block (18 physical + 12 control); 2 blocks (s1, s2); 60 solves |
| acquisition command | `python3 tools/host/mode_convergence/run_paired_scopeB.py --block s1 --max-gb 48` then `python3 tools/host/mode_convergence/run_paired_scopeB.py --block s2 --max-gb 48` |
| analysis command | `python3 tools/host/mode_convergence/analyse_paired_scopeB.py` |
| tag / output directories | tag `pairedB`; `tools/host/mode_convergence/out/paired/pairedB/s1/` and `tools/host/mode_convergence/out/paired/pairedB/s2/` |
| authorisation | NONE; a separate launch authorisation from the TE is required |

## Status of this document

This is the corrected successor to the revision 1 draft
`docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md`. The draft was submitted, reviewed
by the TE, and returned for correction; the governing ruling
`docs/design/te_ruling_2026_12_15_scopeB_preregistration.md` states the correction conditions (A-E) and
the additional rulings (s2, s3, s5, s6, s8) that this revision implements. The revision 1 draft is retained
unmodified in git as the submitted draft; where this revision and the draft differ, this revision governs
and the differences are listed in the table "Changes from the draft" below.

This revision is self-contained. A reader who has not read the draft, the ruling, or any earlier campaign
document can decide whether the acquisition is admissible from this document alone: the scope, the
configuration manifest and the mapping from manifest rows to solver specifications, the two session blocks
and their environment and provenance requirements, the retention and versioning requirements, the metadata
and record schemas including restart and failure metadata, the paired quantities, the reporting and
measurement-object separation, the treatment of missing, failed and mismatched records, the permitted and
forbidden wording, the non-claims, and the deviation policy are all stated here. Every quantity that is
preregistered is written in full; nothing in the scientific scope changes between the draft and this
revision.

No scientific claim is added, removed, or weakened by this revision. The scope (Scope B, three physical
boxes at three mesh steps plus the uniform-fill control arm), the predicted-memory admission cap
(`--max-gb 48`, frozen), the tag and output layout, the aggregation, and the same-host two-session structure
are unchanged. The corrections are operational: retention and versioning of the raw records, source-tree
integrity, normative manifest columns, acceptance wording, restart and failure metadata, thread pinning and
environment admissibility, and the wording of the cost model.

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

| # | draft (rev 1) | this revision (rev 2) | reason |
| --- | --- | --- | --- |
| 1 | raw JSON records were treated as disposable run output; `.gitignore` excluded the whole `out/` tree | raw records ARE versioned evidence: the 60 successful records, both `meta.json` files and every attempt/failure artefact are committed to git, under a narrow `.gitignore` exception for only the two designated `pairedB` directories (section 5) | condition A |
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

- Each block writes into its own **fresh** output directory: `tools/host/mode_convergence/out/paired/pairedB/s1/`
  and `tools/host/mode_convergence/out/paired/pairedB/s2/`. Neither directory may be reused from an earlier
  attempt; a pre-existing non-empty block directory that is not a legitimate resumption of the same block
  (section 5.6-5.8) is a fatal error.
- `s2` may start only after `s1` has **COMPLETED**. Mechanically: the driver refuses to start `s2` unless
  `.../s1/meta.json` exists and records `completed = true`. A block whose `meta.json` records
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

### 4.5 Source-tree integrity (condition B)

Because the two sessions must measure the same solver, the source identity of the runs is a provenance
requirement and is checked mechanically.

(i) **Clean tracked tree at block start.** At the start of each block the driver runs the equivalent of
`git status --porcelain --untracked-files=no` over the solver source paths and the campaign source paths.
The output must be **empty**. A non-empty result (any modified tracked file in those paths) is **fatal**:
the driver records the dirty paths in `source_tree.dirty_paths_start`, writes no solve, and exits non-zero.

(ii) **What is hashed and recorded.** The driver records `repo_head` (`git rev-parse HEAD`) and the sha256
of at least the following:

- the runner: `tools/host/mode_convergence/run_mode_convergence.py`;
- the driver: `tools/host/mode_convergence/run_paired_scopeB.py`;
- the analyser: `tools/host/mode_convergence/analyse_paired_scopeB.py`;
- the solver actually imported: the sha256 of the importing module file `emfit/mode2d.py`, plus a
  per-file sha256 map (`package_files`) of every `.py` file under `emfit/`, plus a combined digest
  (`package_digest`) over that map;
- any compiled extension actually loaded from `build/cpp` at run time, with its sha256.

Which files were hashed is recorded in the metadata, so that the hashed set is auditable.

(iii) **Re-verification.** The driver re-verifies the source hashes and repeats the clean-tracked-tree
check at the **end** of the block, and re-hashes the solver module **immediately before each solve**. Any
change at any of those points is fatal: the block is a **failed acquisition**, recorded as such
(`source_tree.clean_tracked_end = false`, `source_tree.per_case_recheck_ok = false`, dirty paths and hash
differences in the metadata), and no derived quantity may be reported from it.

(iv) **Cross-block identity and identity with disk.** The analysis requires **both** blocks to carry an
**identical** `repo_head` and **identical** source hashes, field by field, and requires that those recorded
hashes still equal the hashes of the corresponding files **on disk at analysis time**. An equal
`repo_head` alone is **not sufficient**: two blocks may share a commit while the working tree, the solver
package or a loaded extension differed.

(v) **Fail closed.** Any violation of (i)-(iv) fails the acquisition closed. There is no partial credit
for "the same code path", no assumption that a dirty path is irrelevant, and no override flag.

### 4.6 Freeze rules

**No commit that touches `emfit/` or `tools/host/mode_convergence/*.py` may occur between the start of `s1`
and the end of `s2`.** The driver and the analyser must be committed and their hashes recorded in the
metadata **before** `s1` begins; the analyser is frozen before the acquisition starts so that it cannot be
tuned to the results. Docs-only or other-path commits during the window do not touch the frozen paths, but
they change `repo_head`; therefore the recorded `repo_head` is `s1`'s head and the analysis checks
**source hashes** (section 4.5) for both blocks rather than relying on the head alone. Any hash difference
in the frozen paths is a failed acquisition.

### 4.7 Driver interface, restartability, and the predicted-memory gate

    python3 tools/host/mode_convergence/run_paired_scopeB.py --block s1 --max-gb 48
    python3 tools/host/mode_convergence/run_paired_scopeB.py --block s2 --max-gb 48

The driver reads the manifest, builds the 30 keys in manifest order, sets and asserts the thread variables
(4.3), performs the start-of-block provenance checks (4.5), and then solves key by key, serial
(`--jobs 1`), writing `cases/<key>.json`, `attempts/<key>.attempt<n>.json` and updating `meta.json` after
each key. Before each solve it applies the predicted-memory admission gate: if the key's `predicted_gb`
(a manifest column) exceeds the frozen `--max-gb` value of 48, the key is **gated** — the driver writes a
`skipped_budget` record and does not attempt the solve. The gate is a **predicted-memory admission
threshold**, not a physical memory ceiling (section 9.1). `--max-gb 48` is frozen for this acquisition and
is never raised after a failure.

Restartability: a block that has not completed may be resumed by launching the driver again for the same
block. The new launch adds a new **incarnation** to `meta.json` (section 6.2), skips keys already usable, and
never rewrites existing records or attempts. A block that has completed is never resumed. `s2` refuses to
start unless `s1`'s `meta.json` records `completed = true`.

## 5. Retention: raw records are versioned evidence (condition A)

### 5.1 What must be retained

The raw record files **are** versioned evidence for this acquisition, not disposable run output. The
following must exist on disk and be **committed to git**: the 60 successful raw JSON records (30 per block,
or fewer only where a key is gated or failed, in which case the corresponding gated/failed record is
retained instead), both `meta.json` files, and **every** attempt and failure artefact. They live under

    tools/host/mode_convergence/out/paired/pairedB/s1/
    tools/host/mode_convergence/out/paired/pairedB/s2/

with the per-block layout:

    <block>/meta.json                        one object per block (section 6.2)
    <block>/cases/<key>.json                 the retained record for <key> (section 6.3)
    <block>/attempts/<key>.attempt<n>.json   every attempt, immutable, 1-based n

### 5.2 The .gitignore exception

The `.gitignore` that excluded the `out/` tree previously excluded these records as well. It now carries a
**narrow exception for only the two designated `pairedB` directories** (s1 and s2), so that exactly this
evidence is trackable and nothing else under `out/` becomes trackable. The exception, the eight `.gitignore`
pattern lines it interacts with, and the demonstration are recorded in
`docs/design/paired_scopeB_retention_evidence.md` (151 lines, sha256
`5b76604b2ca652cb3042fb2ba8b7880a3e2d9a203e2f7bde98951e151a01ee95`). That evidence file quotes the eight
pattern lines verbatim and reports the real `git status --porcelain` output obtained through the git read
tool; its `git check-ignore` table honestly records "not run — git unavailable", because the executor
container has no git binary, and that gap is stated rather than glossed.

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

A **block** is a logical acquisition session identified by the tag `pairedB` and the block name `s1` or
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

### 6.2 meta.json schema

    schema                 "pairedB_meta_v1"
    tag                    "pairedB"
    block                  "s1" | "s2"
    out_dir                repo-relative path of the block directory
    keys                   the 30 manifest keys, in manifest order
    manifest               { path, sha256, rows }
    prereg                 { path, sha256 }        this document
    ruling                 { path, sha256 }        the governing ruling
    repo_head              git rev-parse HEAD at block start
    sources                { runner   { path, sha256 },
                             driver   { path, sha256 },
                             analyser { path, sha256 },
                             solver   { module "emfit.mode2d",
                                        file "emfit/mode2d.py",
                                        sha256,
                                        package_files { relpath: sha256 },
                                        package_digest,
                                        compiled_extensions { relpath: sha256 } } }
    source_tree            { clean_tracked_start bool,
                             clean_tracked_end bool,
                             dirty_paths_start [],
                             dirty_paths_end [],
                             hashes_start {},
                             hashes_end {},
                             per_case_recheck_ok bool }
    env                    { platform, python, numpy, scipy, cpu_count,
                             thread_env_set {},
                             thread_env_inherited {},
                             thread_env_asserted true,
                             thread_assert_checks [ { when "start"|"pre_solve",
                                                       key str|null,
                                                       sequence int,
                                                       ok bool,
                                                       values {} } ] }
    max_gb                 48.0
    gate                   { kind "predicted_memory_admission_threshold",
                             note "not a physical memory ceiling" }
    started                ISO8601 UTC, set by incarnation 1, NEVER reset
    ended                  ISO8601 UTC or null
    completed              bool
    completed_at           ISO8601 UTC or null
    incarnations           [ { incarnation (1-based int), pid, argv [],
                               started, ended (or null),
                               outcome "completed"|"interrupted"|"in_progress"|"aborted",
                               keys_ok [], keys_gated [], keys_skipped [] } ]
    attempts               { key: [ { attempt (1-based int), incarnation,
                                      status "ok"|"error"|"skipped_budget",
                                      file "attempts/<key>.attempt<n>.json",
                                      sha256, timestamp } ] }
    records                { key: { file "cases/<key>.json", sha256, status, attempt } }
    failures               [ { key, attempt, file, sha256, status,
                               note (truncated), timestamp } ]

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
7. **pair closure**: for each configuration unit both closures are present and agree in every field except
   `closure`;
8. both blocks record `completed = true`;
9. the two blocks agree in environment and carry identical source hashes (sections 4.4, 4.5);
10. the current on-disk source hashes equal those recorded in the metadata (section 4.5(iv));
11. all 30 keys per block are either usable-ok or gated (`predicted_gb > 48`).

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

Three code artefacts implement this document: the driver
`tools/host/mode_convergence/run_paired_scopeB.py`, the analyser
`tools/host/mode_convergence/analyse_paired_scopeB.py`, and their tests. The driver and the analyser must be
**committed and hashed before `s1` begins** (section 4.6). Required test evidence — each case must be
rejected with a non-zero exit and no derived output: manifest matching including the `uniform_eps` /
`guard` mapping; paired closure validation; provenance; retention; retry recording; restart handling; and
fail-closed handling of a missing record, a mismatched spec, an invalid timestamp, a source change, a hash
mismatch, an environment mismatch, a mismatched record hash, and a gated-but-within-cap inconsistency.
**No run is authorised yet**: a separate launch authorisation from the TE is required after review of this
revision and of the implementation.

## 14. Points put to the TE

Only two points remain open: (1) final review of this revision; and (2) the launch authorisation. The drop
scope, the 48 GB predicted-memory cap, the output layout and tag `pairedB`, the aggregation, and the
same-host two-session structure are **SETTLED** by the governing ruling and are not reopened here.

## Revision history

- **Rev 1** — `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md`: submitted draft;
  reviewed by the TE and returned for correction with conditions A-E (retention, source-tree integrity,
  control manifest fields, acceptance wording, restart/failure metadata) plus rulings s2, s3, s5, s6, s8.
  Retained unmodified in git as the submitted draft.
- **Rev 2** — this document: corrected successor implementing conditions A-E and the s2/s3/s5/s6/s8 rulings;
  submitted for final TE review; not authorised.
