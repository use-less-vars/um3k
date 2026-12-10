# P1 — spatial 2β residual test: frozen pre-registration

> FROZEN PRE-REGISTRATION — pre-specified analysis of historical data. The commit that introduces this file is the freeze. Outcomes are reported against it, not adjusted to it.

---

## Front matter A — document identity and freeze anchor

| field | value |
|---|---|
| document | `docs/analysis/p1_spatial_2beta_prereg.md` |
| role | FROZEN PRE-REGISTRATION for the R6 "2β residual" test (TE activity 1) |
| repository branch at drafting | `sparams/one-port-contract`, HEAD `eff6595` |
| estimator under test | `tools/host/c9/spatial_2beta.py` |
| estimator code revision | sha256 `38e1dbcfca2e20a7836e4815ef35d199908a8b360f23ce3b65a930bee6428506`, 49772 bytes, 1038 lines (`wc -l`, measured in the container at drafting time) |
| freeze | the git commit that introduces this file; its commit id is the freeze reference for every outcome quoted from this analysis |

The estimator revision above was hashed in the container and matches the revision on which the selftest record of section 18 was produced. If the committed file's sha256 differs from `38e1dbcf…428506` at run time, this pre-registration no longer describes the code and the run is VOID (section 13, section 15).

## Front matter B — corrections to the commissioning brief, verified against the files on disk

The brief that commissioned this document supplied numbers "from the ledger". Before freezing, the four items below were checked directly against the named files. Where the file disagrees with the brief, the **file** value is recorded here and the disagreement is flagged; no value has been silently replaced, and nothing has been rounded.

- **F-1 (stations, medium capture).** The brief's input table gives 406 stations for the medium capture. The file says otherwise: `study_v_stations.size = 811`, `study_i_stations.size = 811`, and the capture's own `variant_box` records `"n_stations": 811, "x_first": 36, "x_last": 846`, `nx = 880`, `n_pml = 12`, `ix_port = 14`, `cells = [36, 120, 240, 400]`. This document uses **811** for the medium capture and flags the brief's 406 as an error in the source ledger. Consequence: the same index window is a *different physical window* on the medium axis (see F-3 and section 6).
- **F-2 (`variant_box` representation).** The brief describes `variant_box` as "present on the two c6_mesh files" carrying "its own `stations`". On disk, `variant_box` is a **JSON string** (dtype `<U336` on the coarse file, `<U424` on the medium file), not a mapping, and it does not carry a per-station index array: on the medium file its `"stations"` key is `[36, 120, 240, 400]`, i.e. the four captured time-series columns (identical to the `station_cells` field), and on the coarse file the key is **absent** altogether. Both files do carry `x_first`, `cell`, `n_stations`, `x_last`, `nx`, `n_pml`. The axis gate of section 6 is therefore specified against the fields that actually exist (plus `stations` where present), which is the implementable form of the brief's requirement and strictly stronger than a membership test.
- **F-3 (far-window span on the medium capture).** With `FAR_N = 150` stations and a last-station window, the physical span is `149 · cell`. For the base/coarse cell `2.6666666666666667e-04` this is `0.03973333333333333` m, as the brief states; for the medium cell `0.00013333333333333334` it is `0.019866666666666668` m (derived arithmetic: 149 × 0.00013333333333333334 — derived here only so that a mismatch is visible, not an estimate of anything measured). The span gate of section 15 is therefore a **PRIMARY-and-coarse** gate; it cannot hold on the medium capture and is recorded as descriptive there rather than silently relaxed.
- **F-4 (capture f0, robustness pair).** The brief gives a single `5.827786408327289e9` Hz for both robustness captures. On disk the two files differ in the last digits: coarse `study_f0 = 5827786408.327288`, medium `study_f0 = 5827786408.327395`. Section 8 records the file values.
- **F-5 (line count of the estimator).** The brief states 1027 lines; `wc -l` on the committed revision reports **1038**. Bytes (49772) and sha256 (`38e1dbcf…428506`) agree exactly with the brief, so the code content is identical — the discrepancy is arithmetic in the ledger, not a different file.

Verified unchanged (hashes recomputed in the container, all three match the brief byte-for-byte):

| path | bytes | sha256 |
|---|---|---|
| `tools/host/c9/out/pulse_pml_capture.npz` | 406892 | `0181496b2dff443c33cd881d5d6e7101d67720659cfdb4bfa078094818121880` |
| `evidence/c6_mesh/coarse_k6_nc30_nacc3375/pulse_pml_capture.npz` | 429490 | `ea88f60d1d596faf178831e259d2b1aed2b4f87fca083178d558d5a1d9f6561f` |
| `evidence/c6_mesh/medium_k12_nc60_nacc6750/pulse_pml_capture.npz` | 847802 | `ba20fddda43fd3b8460e0bb7426e471d819919de30af56f3c7dbbeac62f5eeb1` |

The git blob ids in section 5 were supplied by the source ledger; there is no `git` executable in the analysis container, so they are **not** independently re-verified here and are recorded as ledger values. The content sha256 values above are the operative integrity anchors and are the ones the code checks.

---

## 1. Status and label

This is a **pre-specified analysis of historical data**. The data (section 5) were acquired before this document existed; the question, the statistic, the thresholds, the noise model, the decision table and the output schema below were all fixed by the brief under which this document was drafted, and they are frozen by the commit that introduces this file.

R7b taxonomy labels, per question:

- test **(b)** (is there a spectral line at 2β in the residual?): **`RETROSPECTIVE_INDEPENDENT`**. It is a test devised after the captures existed but with its decision rule, thresholds and noise model fixed before it is computed on those captures.
- the observations that motivated the test (the near-port versus far-window contrast of c6 §4.6, and the whole-record versus far-window β discrepancy): **`POST_HOC`**. They were read off the data first; the test was built afterwards to explain them.

This document is explicitly **NOT** "predeclared before data". What the freezing buys is not chronology but **removal of the analyst's freedom**: after this file is committed, no threshold, window, bin edge, noise parameter, capture role or decision branch may be chosen or adjusted in the light of the answer. This document is committed **before any run of the estimator on the real captures**; the commit id of that commit is the freeze reference against which the eventual outcome is reported.

## 2. Authority and scope

Authorised under the TE ruling as activity (1): **offline estimator recompute and the 2β residual test on existing captures under a frozen spec**.

- **No new electromagnetic solves are authorised by this document.** Nothing here requires or permits a new openEMS run, a new mesh, a new port, or a new frequency sample.
- The **three captures named in section 5 are the only inputs**. Any analysis that reads a fourth capture is outside this pre-registration.
- This test addresses **R6**. If it resolves, it unblocks **Q2 / C6 / C9**.

## 3. The question

Quoted from `docs/analysis/c6_estimator_benchmark.md`, section §4.7 ("### 4.7 The next decisive step, pre-registered", heading on **line 298**), which runs to **line 308**. The wording was verified character-for-character against the file; the on-disk text is line-wrapped and the quotation below reflows it into one paragraph without changing any word:

> the residual `v(x) - model(x)` should (a) be concentrated at small x and decay away from the port, and (b) NOT show a line at spatial frequency 2*beta -- a 2*beta ripple is a reflection, and reflection is bounded at 1 ppm by section 4.3. If (a) holds and (b) holds, the whole-record fit is contaminated by evanescent source structure and the remedy is a near-port exclusion or an added evanescent basis function, not another change of window. If (b) fails, this conclusion is wrong and the reflection route is reopened.

No correction to the wording was needed. The two sub-tests are defined as follows, and only as follows.

**Test (a) — concentration.** Four pre-declared x bins, in metres: `[0.0048, 0.025]`, `[0.025, 0.050]`, `[0.050, 0.075]`, `[0.075, 0.1128]` (the station span cut at 25/50/75 mm; bin 1 is the near-port quarter, bin 4 the far quarter). Statistic

```
Q = mean(|u| in bin 1) / mean(|u| in bin 4)
```

Decision: **`A_HOLDS`** if `Q >= Q_HOLD = 10.0`; **`A_FAILS`** if `Q <= Q_FAIL = 3.0`; otherwise **`A_INCONCLUSIVE`**. A fitted decay length is also reported alongside Q: a straight-line fit of `log(mean|u|)` against x over `BLOCK = 10`-station blocks, restricted to blocks whose mean `|u|` exceeds 3× the last-bin mean, with `decay_length_m = 1/slope`. It is descriptive and does **not** enter the decision. If no block qualifies, or the slope is not positive and finite, the script reports **no decay length** together with a reason string — in that case the decay length is **UNKNOWN** for that capture and the reason is carried verbatim. This is the one number in the schema that may legitimately be absent; it is never guessed and never back-filled.

**Test (b) — absence of a 2β line.** Statistic `gamma_abs` from the joint fit of section 7 (plus its empirical p-value). Four-way decision in the fixed order of section 11.

## 4. What was known before the freeze (blindness ledger)

**Known before freezing:**

- the near-port versus far-window residual contrast of c6 §4.6 (near-port magnitude `2.97e-2`, far-window magnitude `2.4e-4`; the published contrast figure is `2.97 %`);
- the whole-record versus far-window β discrepancy (section 12), which is the source of the bar `T_RELEVANCE`;
- everything in the selftest record of section 18, including the estimator's measured floors.

**Genuinely blind at the freeze:** whether the residual on the real captures contains a **spectral line at 2β** at all, and if so how large. No real-capture residual spectrum at 2β has been computed, plotted or looked at; the estimator has only ever been exercised on synthetic injections, analytic leakage cases and its own selftest harness. That is the whole point of the test.

Also recorded: three pathologies found in the estimator **during construction** were fixed **before** this freeze, and each fix is pinned by a selftest gate so it cannot silently regress:

- **F1 — sign-blindness of the ±k basis.** A naive two-term ±k model with a shared coefficient cannot distinguish `exp(+ikx)` from `exp(-ikx)`. Fixed by carrying four free real coefficients for the ±k pair, so parity is resolved. Gate S2a/S2b.
- **F2 — leakage of near-port evanescent structure into the 2β bin under a bare projection.** A bare one-term projection attributes evanescent structure to `gamma_abs` at the 90–620 ppm level (section 18, S3). Fixed by the joint fit with an explicit `exp(-kappa x)` term. Gate S3/S2c.
- **F3 — miscalibrated MAD-based Z score.** Replaced by an empirical p-value from a seeded null ensemble. Gate S6.

## 5. Inputs (exact, with hashes and git blob ids)

| role | path | bytes | content sha256 | git blob id | f0 (Hz) | stations |
|---|---|---|---|---|---|---|
| **PRIMARY** | `tools/host/c9/out/pulse_pml_capture.npz` | 406892 | `0181496b2dff443c33cd881d5d6e7101d67720659cfdb4bfa078094818121880` | `9905a8e05571337efcfbcfe59ea6aee35e55e428` (first added in commit `eff6595`) | 6146493477.532686 | 406 |
| ROBUSTNESS | `evidence/c6_mesh/coarse_k6_nc30_nacc3375/pulse_pml_capture.npz` | 429490 | `ea88f60d1d596faf178831e259d2b1aed2b4f87fca083178d558d5a1d9f6561f` | `09aa8309ebc2be08250981454a877180e146378d` | 5.827786408327289e9 (ledger) / `5827786408.327288` (file, F-4) | 406 |
| ROBUSTNESS | `evidence/c6_mesh/medium_k12_nc60_nacc6750/pulse_pml_capture.npz` | 847802 | `ba20fddda43fd3b8460e0bb7426e471d819919de30af56f3c7dbbeac62f5eeb1` | `5495e452854a47d4ba15545dbe1509bf6b7d5919` | 5.827786408327289e9 (ledger) / `5827786408.327395` (file, F-4) | 406 (ledger) / **811** (file, F-1) |

**DECISION RULE, stated up front.** The verdict is taken from the **PRIMARY** capture **only**. The two robustness captures are reported **descriptively** and **cannot by themselves flip the verdict**, because there is no numeric reproduction gate for them (different mesh: `k6/nc30` and `k12/nc60` versus the primary geometry; different f0; and for the medium file a different station count and cell, F-1/F-3). Their value is to show whether the same structure appears on a different discretisation — a consistency check on a conclusion that stands or falls on the primary.

**Hash-before-open.** The estimator hashes the file bytes before opening the array data and refuses to run on a mismatch. A run on an unverified input is therefore not reachable through the code path; an input whose sha256 differs from this table yields no numbers at all.

## 6. Axes — mandatory check

`x(i) = (x_first + i) · cell`, with `i = 0 … n_stations−1`.

- **Base / c6-coarse axis:** `x_first = 18`, `cell = 2.6666666666666667e-04` m → x from `4.80 mm` to `112.80 mm`, span `108.00 mm`, station spacing `0.2667 mm`.
- **Medium axis:** `x_first = 36`, `cell = 1.33333333e-04` m (the same physical axis, sampled twice as finely) → `n_stations = 811`, `x_last = 846` (F-1).

**MANDATORY AXIS GATE.** The brief's concern is real and is preserved, in the form the files support (F-2):

1. The naive helper `derive_station_cells` hardcodes `X_FIRST = 18` (the estimator's own axis assembly records `xf_src = "documented literal fw.X_FIRST=18"`), so it reduces algebraically to `18 + arange(N)` for **any** cell. On the medium file (`x_first = 36`, `n_stations = 811`) that silently returns the wrong cell indices — `18 … 423` where the truth is `36 … 846` — and an endpoint membership test (`last index ≤ cutoff`) passes spuriously, because `423 < 857`. The spec therefore requires the derived indices to be checked against the capture's own `variant_box` metadata, element-wise:
   - derived indices **must equal** `arange(x_first_box, x_first_box + n_stations_box)`;
   - the derived last index **must equal** `x_last_box`;
   - where the box also carries a `stations` array (medium file only), that array **must equal** the capture's `station_cells`.
   Any mismatch **aborts the run** and is reported as an **axis error**. It is never worked around, never repaired in-line, and never reported as a physics result.
2. **PRIMARY asymmetry, recorded.** The primary capture has **no `variant_box`** (keys on disk: `rec, cells, dt, f_pulse, arm, walls, nsteps, n_pml, …` — no `variant_box`). Its axis is therefore **manifest-derived**, from `tools/host/c9/out/MANIFEST.json`: `nx = 440`, `ny = 60`, `nz = 33`, `ix_port = 7`, `n_pml = 6`, `n_open = 0`, `cells = [18, 60, 120, 200]`, `station_cells = [18, 60, 120, 200]`, `x_first = 18`, `cell = 2.6666666666666667e-04`. The reader must be told that the primary's axis rests on the manifest while the robustness captures' axes rest on their own embedded box — a genuine asymmetry, not an oversight, and the reason the manifest entry for this capture is treated as an integrity artefact (second deliverable of this freeze).
3. The capture header field `n_stations` counts the four captured **time-series columns** (`station_cells = [18, 60, 120, 200]` in all three files), not the phasor vector length; the phasor length is `study_v_stations.size` (406 / 406 / 811). This distinction is recorded in the manifest as `n_stations_phasor` / `n_stations_phasor_note` and is a standing trap for axis arithmetic.

## 7. Estimator and residual definition

Code: `tools/host/c9/spatial_2beta.py`, code revision sha256 `38e1dbcfca2e20a7836e4815ef35d199908a8b360f23ce3b65a930bee6428506`, 49772 bytes, 1038 lines (F-5).

**Residual.** `v(x)` is the capture's `study_v_stations` phasor along the axis of section 6. The model is the **far-window single-exponential fit** (one forward wave, phase slope `β_far`, decay `α_far`). The residual analysed is the **fractional** residual

```
u(x) = v(x) / model(x) − 1        (dimensionless)
```

Because it is fractional, every amplitude quoted in ppm is a dimensionless ratio multiplied by `1e6`.

**Far window (exact).** `cutoff = nx − n_pml − guard` with `FAR_N = 150`, `GUARD = 11`:
`cutoff = 423` for the base/coarse geometry (`440 − 6 − 11`), `857` for the medium geometry (`880 − 12 − 11`); the condition `js <= cutoff` always holds and is asserted. For the primary the window is station indices **256 … 405**, i.e. `x = 73.066666666667 mm … 112.80 mm`, span **0.03973333333333333 m**. That span reproduces the committed `refit_windows.csv` and is a gate (section 15). Note F-3: the same 150-station window is half as long in metres on the medium axis, so the span gate is not transferable to that capture.

**Joint-fit model.**

```
u(x) ≈ Γ₊·e^{ +i k x} + Γ₋·e^{ −i k x} + c·exp(−κ x)
```

- four free **real** coefficients for the ±k pair (so parity is resolved, per F1) and two for the evanescent term;
- `k = 2β` at the analysis frequency of section 8;
- `κ` on a 60-point log grid over `[20.0, 2000.0]` 1/m, refined to `1e-6` relative;
- `gamma_abs = |Γ₊|`.

**Separability justification.** Over the 108 mm record a 2β ripple completes about **4.45 cycles**, while `exp(−κx)` with `κ ≥ 20` 1/m is monotone with decay length `≤ 50 mm`. The oscillatory and monotone components are therefore separable on this record by construction, which is what licenses quoting `gamma_abs` as a line amplitude rather than a fit artefact.

## 8. Analysis frequency

- **Primary:** `f0 = 6146493477.532686` Hz.
- **Robustness pair:** `f0 = 5.827786408327289e9` Hz (ledger); file values `5827786408.327288` (coarse) and `5827786408.327395` (medium), see F-4.

**Recorded deliberately:** the primary is **NOT** the `5.8278 GHz` figure quoted in the c6 report. The capture behind c6 §3.6/§4.6 is the **6.1465 GHz** one. This is established by three independent matches, not by assumption:

1. `study_beta = 129.80678390351662` rad/m (the whole-record β quoted for this capture);
2. the §3.6 far-window `β/α` pair equals `refit_windows.py`'s `REF["xbase"]` entry;
3. the geometry equals the `estimator_benchmark.py` `BENCH` constants.

This is written down because a reader comparing this document with the c6 report would otherwise conclude the wrong file had been analysed.

## 9. Noise model (declared, not estimated)

```
sigma(x) = a_near·exp(−kappa_noise·x) + sigma_far
```

FROZEN values: `sigma_far = 2.4e-4`, `a_near = 3.0e-2`, `kappa_noise = 200.0 1/m`, `n_draws = 1000`, `NULL_SEED = 20261`.

**Honest note.** `a_near` and `sigma_far` are the published magnitudes of the near and far residual bins in c6 §4.6 (`2.97e-2` and `2.4e-4`), so they are derived from the very data being tested. This is a **declared conservative choice**, not a blind estimate: it inflates the null distribution toward the observed envelope, which biases the test **away** from claiming a detection — a null that survives this noise model is the stronger statement, and a detection has to clear a bar built from the data's own envelope. The values are fixed **before** the run, so they cannot be tuned afterwards.

For the robustness captures the **same frozen values** are used, so that the statistics are comparable across captures. That, too, is a declared choice and not an estimate; it is recorded here so it cannot later be presented as a fitted noise model.

## 10. Sensitivity floor

FROZEN: **`sensitivity_floor = 9.087335e-6`** (9.087 ppm), the **maximum** of the two structure tests in the estimator's selftest:

- single-term evanescent leakage under the joint fit: `LEAKAGE_FLOOR_JOINT_PPM = 9.526860e-01` ppm;
- a two-term near-port structure `3.0e-2·(0.7·e^{−100x} + 0.3·e^{−400x})`: **9.087 ppm**.

The conservative maximum is used because real near-port structure may carry more than one decay constant: one basis function was shown sufficient at the ~9 ppm level, but **not below it**, so the multi-decay case sets the advertised floor. Both numbers are **deterministic** (fixed seed, no RNG in the structure tests) and are re-printed by `--selftest`, so they can be re-derived from the committed script at any time by anyone.

The floor is passed into `decide_b` on the command line. The code refuses to run without it, and there is **no default anywhere** in the code path — a missing floor is a hard error, not a silent 0.

## 11. Decision rule for test (b) — four-way, in this order

| order | condition | decision string |
|---|---|---|
| 1 | `sensitivity_floor >= T_RELEVANCE` | `B_INCONCLUSIVE` |
| 2 | `gamma_abs >= T_RELEVANCE` | `B_FAILS_REFLECTION_REOPENED` |
| 3 | `p < P_CUT` and `gamma_abs < T_RELEVANCE` | `B_DETECTED_BUT_INSUFFICIENT` |
| 4 | otherwise | `B_HOLDS_AT_RECORD_SENSITIVITY` (reporting the bound `gamma_abs + 2·sigma_gamma`) |

with `T_RELEVANCE = 1426e-6` and `P_CUT = 0.01`. The branches are evaluated **in this order** and the first matching branch decides; branch 1 is checked first precisely so that an unsharp estimator can never masquerade as a null result.

Meaning of the four outcomes in words:

1. **`B_INCONCLUSIVE`** — the estimator is not sharp enough to answer the question at all. Nothing may be concluded about reflections.
2. **`B_FAILS_REFLECTION_REOPENED`** — a 2β ripple at least as large as the whole discrepancy exists; the reflection route is reopened and the short-record/near-port explanation **fails**.
3. **`B_DETECTED_BUT_INSUFFICIENT`** — a 2β line is statistically present but too small to explain the discrepancy on its own.
4. **`B_HOLDS_AT_RECORD_SENSITIVITY`** — no 2β ripple large enough to matter, so the near-port evanescent explanation survives **at the record's sensitivity** (and only at that sensitivity — see section 14).

## 12. `T_RELEVANCE` — provenance and a reconciliation flag

`T_RELEVANCE = 1426e-6` (1426 ppm) is the campaign's **recorded** whole-record versus far-window β discrepancy, and it is kept as the frozen bar.

**RECORDED HONESTLY:** the arithmetic from the two committed numbers does **not** reproduce 1426 ppm. With `β_whole = 129.80678390351662` rad/m and `β_far = 129.625592238` rad/m, the difference is `0.1811916655` rad/m, which is **1397.8 ppm relative to β_far** and **1395.9 ppm relative to β_whole**.

The frozen threshold is kept at the **larger** 1426 ppm figure. That can only make the bar **stricter**, never looser: a line that clears 1426 ppm would also clear 1397.8 ppm, but not conversely. Changing it now — after the ledger figure is known and before the answer — would be a protocol violation and is not done. Instead, **the run MUST print both recomputed figures in its receipt** (`discrepancy_recompute.beta_whole`, `beta_far`, `ppm_vs_far`, `ppm_vs_whole`, `T_RELEVANCE_ppm`) so that the gap between 1426 and 1397.8 is on the record from the first run rather than discovered later.

**Flagged to the TE:** a documentation inconsistency in the source ledger. It is to be fixed upstream in the ledger, **not** by editing `T_RELEVANCE` here.

## 13. Acceptance, falsification and aborts — stated as falsifiable claims

**Voids (no physics may be claimed at all):**

- If the far-window span differs from `0.03973333333333333` m → the run is **VOID**.
- If the derived axis disagrees with the capture's `variant_box` fields as specified in section 6 → the run is **VOID** (axis error).
- If any input's content sha256 differs from section 5 → the run is **VOID** (the code will refuse in any case).
- On the PRIMARY capture, if the test-(a) bins fail to reproduce c6 §4.6's near `2.97e-2` and far `2.4e-4` within a factor **1.5** → the run is **VOID**, because the pipeline is wrong, not the physics. (This gate is the reason a null result cannot later be blamed on the estimator.)
- **NOT_ANALYSED_BY_FROZEN_ESTIMATOR.** If the estimator's frozen far-window assertion rejects a capture whose axis is not the 406-station primary axis (the medium capture carries 811 stations, see F-1; the frozen `149·cell` window would be a half-length physical window on it, see F-3), that capture is recorded with the status string `NOT_ANALYSED_BY_FROZEN_ESTIMATOR` and the assertion text reproduced verbatim in `run.log`. This is a **mechanical limit of the frozen instrument, not a physics result and not a negative finding**: it may not be quoted as evidence for or against any reflection hypothesis, no alternative window is fitted for it, and no amendment is issued for it. Deciding the window after seeing that the frozen one does not apply would be exactly the post-hoc freedom this document exists to remove.

**Decisions (both declared before the run):**

- Test (a) is decided by the Q thresholds of section 3 (`Q_HOLD = 10.0`, `Q_FAIL = 3.0`).
- Test (b) is decided by the table of section 11 (`T_RELEVANCE = 1426e-6`, `P_CUT = 0.01`, frozen floor input).

**Committed interpretations:**

- **If (a) holds AND (b) returns `B_HOLDS_AT_RECORD_SENSITIVITY`** → the near-port evanescent explanation is supported **for the far-window discrepancy**, and the remedy is a **near-port exclusion** or an **added evanescent basis function in the MODEL** — not another change of window.
- **If (b) returns `B_FAILS_REFLECTION_REOPENED`** → c6 §4.7's conclusion is **WRONG** and the reflection route is **reopened**. This is a genuine possible outcome, and this document commits in advance to reporting it as such.
- **`B_INCONCLUSIVE`** and **`B_DETECTED_BUT_INSUFFICIENT`** are reported **as themselves**, with no reinterpretation in either direction.

## 14. Power statement — what this test can and cannot claim

> **CAN:** decide whether a 2β ripple **large enough to explain the ~1400 ppm** whole-record-versus-far-window discrepancy exists in the residual.
>
> **CANNOT:** test the **1 ppm** reflection bound of c6 §4.3. A null result here must **NEVER** be cited as evidence for 1 ppm.

The estimator's demonstrated sensitivity is **~9 ppm** against near-port structure and **~26.6 ppm** against a wrong-parity 2β line — roughly **two orders of magnitude coarser** than the 1 ppm bound. Provenance of the two numbers:

- **9.087 ppm** — `SENSITIVITY_FLOOR_PPM` from the selftest (section 10).
- **26.6 ppm** — the wrong-parity leakage into `gamma_abs` measured when a `1e-3`-amplitude **−2β** line is pushed through the whole pipeline: joint `gamma_abs = 2.661e-05` at `kappa_hat = 23.04` (section 18, S2c).

## 15. Reproduction gates (all must print PASS in the receipt)

1. far-window span `== 0.03973333333333333` m (primary; see F-3 for why this is not applied unchanged to the medium capture).
2. far-window fit on the primary reproduces `beta_far = 129.625592238` rad/m and `alpha_far = 0.746013241` 1/m — tolerance: **"agreement to the digits quoted in c6 §3.6"**, i.e. the code must reproduce those digits at the precision it prints them.
3. derived station cells `==` the capture's own box metadata (`arange(x_first, x_first+n_stations)`, `x_last`, and `stations == station_cells` where present — section 6) for the robustness captures, and `==` the manifest-derived axis (`18 + arange(406)`) for the primary. A capture rejected by gate 1 or gate 3's axis assertion is recorded as `NOT_ANALYSED_BY_FROZEN_ESTIMATOR` (section 13) and yields no analysis record — never a record with nulls in it.
4. input content sha256 `==` the value tabulated in section 5, checked before opening.
5. selftest gates **S0, S2a, S2b, S6** pass on the committed script revision (`38e1dbcf…428506`).

`test_a.decay_length_m` is `null` only when the script also emits its `decay_reason`; the reason string is recorded in `run.log`, so an absent decay length is a **reported** UNKNOWN, never a silent one.

A failed gate **voids the run**; it is **not** retried with different settings.

## 16. Output schema

One JSON record per capture under `evidence/p1_spatial_2beta/` as `<label>.json`, plus `receipt.json`, plus `run.log`. This is a **schema, not a promise of values** — every key must be present, and no key may be silently null.

```
spec                {path, sha256, commit}
capture             {path, bytes, sha256, git_blob, f0_hz, n_stations,
                     x_first, cell_m, x_span_m, variant_box_present}
axis_check          {box_stations_present, derived_equals_box, note}
far_window          {start_index, end_index, x_start_m, x_end_m, span_m, span_ok}
model_fit           {beta, se_beta, alpha, se_alpha, rms_log, rms_phase_deg, n}
reproduction_gate   {each gate, boolean}
test_a              {bins_m, mean_abs_u, q, decision, decay_length_m}
test_b              {gamma_abs, gamma_re, gamma_im, sigma_gamma, kappa_hat,
                     amp_neg, rms_resid, rms_resid_one_term, p, p99,
                     null_median, n_draws, seed, sigma_far, a_near,
                     kappa_noise, sensitivity_floor, decision, bound_2sigma}
discrepancy_recompute {beta_whole, beta_far, ppm_vs_far, ppm_vs_whole,
                     T_RELEVANCE_ppm}
selftest            {script_sha256, LEAKAGE_FLOOR_JOINT_PPM,
                     SENSITIVITY_FLOOR_PPM, gates}
outcome_strings     must be non-empty for every field -- a null outcome never
                    silently passes
```

**Non-analysed captures.** A capture that section 13 records as `NOT_ANALYSED_BY_FROZEN_ESTIMATOR` produces no record of the schema above at all. It produces instead a single-line entry in `receipt.json` carrying `status`, the capture path, its content sha256, and the verbatim assertion text. Writing a schema-shaped record full of nulls for such a capture is prohibited: a null is indistinguishable from a not-yet-filled field, and this schema is defined so that every key that exists has a value.

**Rule 23 receipt fields** (machine-readable, per run): check id and version; input paths with SHA-256; the execution command and the code revision; a **non-null explicit outcome**; output path with its own hash; a timestamp.

## 17. Post-freeze prohibitions

After the freeze commit:

- **no** changing `T_RELEVANCE`, `P_CUT`, the far window, the (a) bins, the noise parameters, or the decision table;
- **no** adding or dropping captures in the PRIMARY role;
- **no** re-running with different flags and reporting the favourable run;
- **no** quoting a number from a run whose gates did not all print PASS.

If a genuine bug is found, it is recorded as a **dated AMENDMENT** that supersedes this document with a new commit; **the original run's outcome still stands as recorded**, and the amendment must state what changed and why. Any deviation from this document is a **protocol violation** and must be stated as one in the results document.

## 18. Selftest record (measured, verbatim from the committed script)

Printed by `--selftest` at revision `38e1dbcf…428506`:

| gate | measured | bar | verdict |
|---|---|---|---|
| S0 | rel `1.477e-16` | `1e-15` | PASS |
| S2a | rel `2.168e-16`, stray `amp_neg 2.711e-19` | — | PASS |
| S2b | `amp_neg` rel `2.168e-16`, stray `amp_pos 1.533e-16` | `1e-9` | PASS |
| S3 (leakage, joint) | `gamma_abs 9.527e-01 / 6.344e-04 / 6.827e-06` ppm at `κ 100/200/400`, `kappa_hat 100.62/200.00/400.00`; bare one-term projections on identical inputs `620.27/331.75/90.01` ppm | — | PASS |
| S3b (two-term) | `9.087e+00` ppm, `kappa_hat 105.73` | — | PASS |
| S4 (masking) | `4.839391e-04` vs `5.000000e-04`, rel `3.212e-02` | `0.20` | PASS |
| S5 (strong line) | `1.451136e-03` vs `1.500000e-03`, rel `3.258e-02` | `0.15` | PASS |
| S6 (null calibration) | median p `0.500999` in `[0.35, 0.65]`; `p_at_ensemble_max 0.001998` | `<= 0.01` | PASS |

**S2c — informational (end-to-end line recovery).** A `+2β` line pushed through the whole pipeline is recovered at `amp_pos = 9.908578e-04` from an injected `1e-3` (rel `9.14e-03`); the `−2β` mirror gives `amp_neg = 1.008428e-03` (rel `8.43e-03`). The **joint** fit returns `gamma_abs = 2.661e-05` on the `−2β` case (correct null behaviour — the wrong parity is suppressed, measured ratio ≈ 37×) and `gamma_abs = 9.895372e-04` on the `+2β` case. A genuine `+2β` line therefore survives the joint fit with **under 1 %** amplitude loss: the estimator does not eat real reflections, which is what makes test (b) meaningful.

## 19. Provenance

| class of number | source |
|---|---|
| section 18 selftest values, S3/S3b floors, S2c injections | `--selftest` of the committed script `tools/host/c9/spatial_2beta.py` at sha256 `38e1dbcf…428506` |
| `f0`, `study_beta`, `study_eps_eff`, geometry (`nx, ny, nz, ix_port, n_pml, n_open, cells, station_cells`), station count, sha256, bytes | `tools/host/c9/out/MANIFEST.json` (primary) and the captures' own headers/`variant_box` (robustness) |
| §4.7 quotation, §4.6 near `2.97e-2` / far `2.4e-4`, §3.6 `β_far` / `α_far`, the 1 ppm bound of §4.3 | `docs/analysis/c6_estimator_benchmark.md` |
| far-window reproduction (`refit_windows.csv`, `REF["xbase"]`) | `refit_windows.py` |
| `BENCH` geometry constants | `estimator_benchmark.py` |
| git blob ids | the source ledger (`git ls-tree`), not re-verified: no git in the analysis container |

**No number in this document was computed from the capture phasors by hand outside the committed script.** The only arithmetic performed here is the two ppm reconciliations of section 12 and the `149 · cell` spans of F-3, both written out above so they can be checked line by line.

---

## AMENDMENT — 2026-12-10 — estimator defects, corrected re-run, and the v2.1 outcome

> **DATED AMENDMENT under section 17.** Appended to this document on `2026-12-10`. Sections 1–19 above are **not** edited, renumbered or retitled; they remain the frozen pre-registration exactly as committed. This amendment supersedes the **estimator artifact**; it does **not** supersede the void record (A.1, A.20).

### A.1 Standing of the freeze and the void record

The freeze commit `2f11c37` and the void record commit `c689e4a` **stand unchanged**. The original run's outcome remains **VOID**, for the four reasons already recorded: the flat ~1.9 bins; `kappa_hat` pinned at the grid floor on both the primary and the coarse capture; the amplitude undetermined; and the absent gates / `selftest_numbers` / `discrepancy_recompute`. **Nothing in this amendment rehabilitates that run.** What follows records six defects found after the freeze, the correction of each, and the outcome of the corrected re-run.

### A.2 Defect 1 — the dropped phase intercept (the primary defect)

`fit_far` (`far_window.py:125-138`) fits the full unwrapped phase line `phi(x) = a_f + b_f·x` and returns the intercept as `phi0 = a_f`. `fit_model` (`spatial_2beta.py:256-261`) forwarded `beta`, `alpha` and `logA` to the residual and **dropped `phi0`**. `fractional_residual` then divided by `exp(logA - alpha·x)·exp(-1j·beta·x)`, i.e. by a model with **zero phase intercept**.

Consequence: `u = exp(1j·phi0)·(1+eps) − 1`, so `|u| = 2·|sin(phi0/2)|` **exactly**, constant in `x`. Measured `phi0 = 8.803630032` rad (`504.410845` deg, equivalent to `2.52044` rad) and `2·|sin(phi0/2)| = 1.904317`, which is the observed flat far-window `|u|` value to every digit. **The amplitude was never wrong:** `|v/model| = 1.0008` at every probed station and `angle(v/model) = 2.5205` rad, constant. This is a pure constant phase-convention defect, and it is in the **code**, not in the section-13 gate text.

**Why the selftests could not catch it — recorded as a lesson, not as an excuse.** S0 / S2a / S2b / S2c / S3 / S3b / S4 / S5 inject synthetic fields through a `_u_of` whose base carries **zero phase offset**, so a dropped phase intercept is invisible to them **by construction**. Every gate of section 15 and every gate of section 18 was satisfied by a code path that discarded the intercept, because no injected case ever had a non-zero one.

**Fix (v2.1).** `fit_model` now returns `phi0`; `fractional_residual` takes `phi0 = 0.0` — a default that preserves the synthetic selftests **byte-for-byte** — and multiplies the model by `exp(+1j·phi0)`; both call sites pass the `phi0` of the fit that produced their model.

### A.3 Defect 2 — inverted decay-length sign

`concentration()` guarded `slope <= 0.0` as a failure and computed `decay = 1.0/slope`. A **decaying** `|u|` has `log|u|` slope **negative**, so the guard rejected exactly the case it exists to accept, and `1/slope` carried the same sign error.

The v2 smoke run actually hit this. It reported `decay_length_m` null with reason

```
log(mean|u|) vs x slope -7.645889e+01 is not positive and finite, so |u| does not decay with x
```

i.e. it discarded a genuine decay. **Fix (v2.1):** the failure condition is now `slope >= 0.0` and the decay length is `-1.0/slope`. The discarded value was `1/76.45889 = 1.30789e-02` m.

### A.4 Defect 3 — gate 5 omitted the new gated selftest

The `flags` list in `reproduction_gates()` was `(gate_s0, gate_s2a, gate_s2b, gate_s6)`. **S6b** — the kappa-boundary selftest — was reported but could not void gate 5. It is now in the list.

### A.5 Defect 4 — section-16 receipt conformance

The receipt carried only `selftest_numbers` with `gates` nested inside it, and no top-level `reproduction_gate` or `selftest` block — a non-conformance with the section 16 schema. It now emits `reproduction_gate`, `selftest` `{script_sha256, LEAKAGE_FLOOR_JOINT_PPM, SENSITIVITY_FLOOR_PPM, gates}`, `bin_reproduction`, and non-null Rule 23 fields: `check_id "P1-spatial-2beta"`, `check_version "v2.1"`, `inputs` (path + sha256), `command`, `code_revision`, `outcome`, `output_path`, `timestamp_utc`.

### A.6 Defect 5 — section 13's bin-reproduction condition is now machine-checked

Section 13's bin-reproduction condition was **never implemented as a code gate**; it was hand-ruled. It is now machine-checked by `bin_reproduction`.

**Provenance, stated plainly.** The criterion (factor band **1.5**), the reference values (`2.97e-2` and `2.4e-4`) and the bin-to-reference mapping are all taken from section 13 and from the void record `c689e4a` **verbatim**. The mapping was **NOT** chosen after seeing v2.1's numbers: the void record applied the same mapping (bin 1 to near, last bin to far) to the same flat 1.9 bins. **No tolerance was chosen by the implementer.**

### A.7 Defect 6 — section 15's gates are PRIMARY-scoped

Section 15's gates are **PRIMARY-scoped** (gate 4 pins the primary capture's sha256), so applying them to the coarse capture printed a false `RUN VOID`. `applies_to_this_capture` and `scope` were added; a non-primary capture now prints

```
NOT APPLICABLE - section 15 gates are primary-scoped (gate 4 pins the primary sha256)
```

### A.8 Estimator artifacts and their hashes

- **Original frozen estimator:** sha256 `38e1dbcfca2e20a7836e4815ef35d199908a8b360f23ce3b65a930bee6428506`, 49772 bytes, 1038 lines.
- **Intermediate v2** (superseded; **not** the operative artifact): sha256 `274ccb46792de0eabfb5fa2daaeb29d90fc795169c40c591bf5bbd8801adf6eb`, 63486 bytes, 1285 lines.
- **OPERATIVE v2.1:** sha256 `58e398b884ecbe04bba23f043cc3f2a28d8cb4a1c2a092459ab12b70581d716a`, 71294 bytes, 1430 lines.

### A.9 No frozen parameter moved

`T_RELEVANCE = 1426e-6`, `P_CUT = 0.01`, `Q_HOLD = 10.0`, `Q_FAIL = 3.0`, the far window `256 … 405`, the four test-(a) bins, `KAPPA_MIN 20.0`, `KAPPA_MAX 2000.0`, the 60-point kappa grid, and the noise parameters are **all unchanged**.

Critically, the two measurement floors are **BIT-IDENTICAL** after the phase fix: `LEAKAGE_FLOOR_JOINT_PPM = 9.526860e-01` and `SENSITIVITY_FLOOR_PPM = 9.087335e+00`. **No re-freeze of the floors was required or performed.**

The re-run used the same frozen flags:

```
--sensitivity-floor 9.087335e-6 --sigma-far 2.4e-4 --a-near 3.0e-2 \
--kappa-noise 200.0 --n-draws 1000
```

Selftest: **SELFTEST PASS** (S0, S2a, S2b, S4, S5, S6, S6b).

### A.10 Pipeline verification against c6 §3.6 — the load-bearing number

c6 §3.6 quotes the `beta_far` residual rms over stations 256 … 405 as `2.446e-4`. v2.1's `far_window_rms_abs_u` over the **identical 150 stations**, from the **identical far-window fit**, is `2.447534722391883e-4`: ratio `0.9993729517388079`, a reproduction to **0.06 percent**. Same fit, same station set, RMS on both sides.

This is treated as the substantive verification that the capture, the derived axis, the far-window model and the (now corrected) residual convention all agree with c6.

### A.11 Disclosure — the section-13 comparison is over partly unlike statistics

The section-13 references are c6 **residual RMS** figures (`2.97e-2` = whole-record `study_beta` residual rms over all 406 stations; `2.4e-4` = far-window `beta_far` residual rms over the last 150 stations), whereas the emitted bins are **mean `|u|`**. The gate is therefore a **factor band over partly unlike quantities** and must be disclosed as such.

Applied by its letter it **passes**: `near_ratio = 1.1716669172840892`, `far_ratio = 1.419291268975912`, band `1.5`, `near_ok` true, `far_ok` true. Note the far side has only **5.4 percent** margin.

### A.12 Disclosure — the gauge

After the fix the residual is de-rotated by the fitted far-window phase intercept `phi0`. This is **not a free parameter**: `phi0` is the intercept of the very phase line whose slope yields `beta`, so removing it is the self-consistent choice, and the alternative — leaving an arbitrary global phase in — is what produced the flat 1.9. **`Q` and the bins are defined relative to this gauge.**

### A.13 Result (a) — `A_HOLDS`

`Q = 149.90377550549468` against `Q_HOLD = 10.0` (`Q_FAIL` is `3.0`). The four bin mean-`|u|` values are `2.534850e-02`, `4.826510e-03`, `6.731536e-04`, `1.690985e-04` — a monotone four-decade decay, versus a flat 1.90 before the fix. The near/far concentration is **decisive, not marginal**.

### A.14 Result (b) — `B_DETECTED_BUT_INSUFFICIENT`

- `gamma_abs = 3.421743753572897e-04`, `sigma_gamma = 5.7395034068709613e-05` (about **5.96 sigma**);
- `p = p99 = 0.000999000999000999` — the null ensemble's resolution floor, `1/1001`;
- `p99_null = 1.500362e-04`; `gamma_neg = 1.9400680386591354e-04`;
- `kappa_hat = 80.70274180764721` 1/m, `kappa_at_boundary` **FALSE**, bracket `[75.38781950776725, 88.12472855547146]` — an **interior** minimum, unlike the void run's pinned `20.000007528186824`;
- `decay_length_m = 1.3078923730030282e-02` m.

**THE AMPLITUDE IS DETERMINED.** `gamma_abs = 3.4217e-4` is below `T_RELEVANCE = 1.426e-3` by a factor **4.17**, so the line is detected against the noise-only null but is **far too small to carry the discrepancy**.

### A.15 The void run's `B_DETECTED_BUT_INSUFFICIENT` remains disowned

The void run also emitted the string `B_DETECTED_BUT_INSUFFICIENT` (at `gamma_abs = 1.414713e-03`). That earlier emission **remains DISOWNED and must never be quoted**: its kappa was pinned at the grid floor, so its amplitude was not determined. This amendment's `B_DETECTED_BUT_INSUFFICIENT` rests on a **corrected residual and an interior kappa**. The two must never be conflated.

### A.16 Section 13 gap — no interpretation is licensed for this pair

Section 13's committed interpretations cover (a) holds **with** `B_HOLDS_AT_RECORD_SENSITIVITY`, and separately `B_FAILS_REFLECTION_REOPENED`. It does **NOT** pre-commit an interpretation for the pair actually obtained: (a) `A_HOLDS` with (b) `B_DETECTED_BUT_INSUFFICIENT`.

Per section 13's own rule, `B_INCONCLUSIVE` and `B_DETECTED_BUT_INSUFFICIENT` are reported **as themselves**, with no reinterpretation in either direction. **No interpretation is licensed for this pair.** This is a **pre-registration gap**, and it is **NOT** resolved by inventing one after the fact.

### A.17 What this does to R6

The observed whole-record versus far-window discrepancy, associated with near-port model mismatch, is now **measured rather than inferred**: the residual is concentrated near the port (`Q = 149.9`) and decays with a length of `1.307892e-02` m. A **real** `2β` reflection component exists at `3.4217e-04`, but it is **4.17 times too small** to account for the discrepancy.

The discrepancy recompute is on the record: `beta_whole = 129.80678390351662`, `beta_far = 129.6255922383317`, `ppm_vs_far = 1397.807809832566`, `ppm_vs_whole = 1395.856670477166`, against the retained ledger bar `T_RELEVANCE_ppm = 1426.0`. **The bar was NOT edited to match the recomputation.**

### A.18 Open caveats

- `gamma_neg = 1.9400680386591354e-04` is **57 percent** of `gamma_abs`. A single travelling port reflection in this basis should populate `+2β` only, so a comparable `−2β` component indicates that part of the residual is **not** one clean travelling reflection.
- `kappa_hat = 80.70274180764721` 1/m corresponds to a decay length of `12.39` mm, and the independent block decay length is `13.08` mm. Agreement to about **5.5 percent** is suggestive internal consistency, but the two are **not the same quantity** and must **not** be presented as a mutual confirmation.

### A.19 Protocol deviations

1. The void run was invoked with `--run` only, which is why `selftest_numbers` was `{}` and gate 5 was absent. The v2.1 run used the canonical `--selftest --run`, and `main()` was changed so that combination falls through into the run instead of exiting after the selftest.
2. Evidence for this re-run was written to a **new** directory `evidence/p1_spatial_2beta_v2/` so that the committed void record `evidence/p1_spatial_2beta/` is untouched — rather than to the path section 16 names.
3. The script has **no JSON writer** — it prints its receipt to stdout — so each `<label>.json` is the printed receipt object extracted **verbatim** from `<label>.log` and re-parsed, not a file the estimator wrote. `receipt.json` is a byte copy of `primary.json`.
4. The medium capture again returned `NOT_ANALYSED_BY_FROZEN_ESTIMATOR` with the assertion

   ```
   load_capture: study_v_stations has shape (811,), expected (406,) - refusing to analyse.
   ```

   the pre-declared mechanical outcome (section 13). **No alternative window was fitted and no amendment is issued for it.**
5. The coarse capture ran at exit 0 with gates reported `NOT APPLICABLE` (primary-scoped, A.7); per section 5 it is **descriptive only** and carries **no verdict**.

### A.20 Closure

This amendment **supersedes the estimator artifact but NOT the void record**. The operative estimator is **v2.1**, at sha256 `58e398b884ecbe04bba23f043cc3f2a28d8cb4a1c2a092459ab12b70581d716a` (A.8). **Any future use of this analysis must quote the v2.1 receipt in `evidence/p1_spatial_2beta_v2/`.**

