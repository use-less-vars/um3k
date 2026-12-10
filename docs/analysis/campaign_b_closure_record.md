# Campaign B — Closure and Historical Refit Record

**Document kind:** analysis record — closure and historical refit, no solve executed.

**Subject:** Campaign B's surviving log-reported propagation constants, re-expressed as effective permittivity at the accepted configured analysis frequency.

**Scope boundary:** what the surviving logs establish, what they cannot, and what a successor must record. Not a measurement campaign; not a clearance result; not a pre-registration.

## 1. Authority and scope — two rulings kept distinct

Campaign B was closed by the first theory-review ruling in these words — the reviewer's own, reproduced without alteration [V]:

> "HISTORICAL COMPUTATIONAL RESULTS PRESERVED. RAW NUMERICAL EVIDENCE LOST. QUANTITATIVE CLEARANCE CONCLUSION NOT ADMITTED."

The closure was then revised in exactly one respect. The revision opens [V]:

> "This changes my earlier Campaign B ruling in an important but limited way. The frequency is **recoverable from the configuration and execution evidence**, even though the raw numerical arrays are lost."

The two rulings are kept distinct here, and this record is where the distinction is enforced. The closure admits no quantitative clearance conclusion; the revision does not withdraw that. What the revision adds is narrower: the configured analysis frequency is recoverable from committed configuration and execution evidence, and a frequency-normalised historical refit of the logged propagation constants is authorised. Nothing in the revision admits a clearance conclusion, a physical-validation claim or a clearance-plateau claim.

What this document is: the closure record, a mechanical re-expression of the eight surviving log-reported propagation constants as effective permittivity at the accepted frequency, labelled `LOG_REPORTED_CONFIG_NORMALISED`, and an account of what that re-expression cannot support.

What this document is not: a recovered measurement campaign, an independently validated clearance result, a pre-registration, or an authorisation for new solves. No solve was run to produce it and none is licensed by it.

## 2. The accepted frequency, and what established it

The frequency basis is a source literal, not a value inferred from the surviving data [V]:

- `tools/host/box/trackA_energy.py:91` declares `F0 = 5.827786408327289e9` as a module literal, with no command-line override path.
- `tools/host/box/boxstudy.py:1070` passes it through unchanged — `cell=cell, dt=cell_dt, f0=float(T.F0),` is the sole pass-through.
- Every producing log prints the resolved configuration in its banner (`f0 = 5827786408.327289 Hz`, `lambda0 = 51.4419 mm`); the refit parses all nine banners and reports them identical: `f0 = 5827786408.327289 Hz  (5.827786 GHz), parsed from every banner: 9/9 logs agree exactly`.
- Each log's tone line reports the realised tone against f0: |df|/f = 0.000e+00 for seven of the eight producing runs, and 1.833e-14 for mesh-k12-nc18 [V].
- The committed specs under `solves/specs/` carry no frequency token at all; the spec defers the tone to the driver [V].

On that evidence the reviewer ruled [V]:

> "**ACCEPT WITH CONDITIONS. A frequency-normalised historical refit is now authorized.**"

> "I accept the configured frequency: **f_0 = 5.827786408327289 GHz** as the frequency basis for a historical Campaign B refit."

**Unit note (for the record, not a dispute).** The ruling writes the digits of the Hz literal with the unit GHz: f_0 = 5.827786408327289 GHz. The source literal is 5.827786408327289e9 Hz, which is the same frequency, and the logs print it as 5.827786 GHz. Every expression in this record carries the source literal in Hz, f_0 = 5827786408.327289 Hz [V], and names its unit, so no computation propagates a factor of 1e9.

**Limit.** This establishes the *configured analysis* frequency — the frequency the drivers were told to use and did use. It does not establish that the field oscillated at that frequency in the domain: a field-level check of the spectral content needs the arrays, and the arrays are gone [V]. The refit in §4 is a normalisation of logged numbers, not a spectral measurement.

## 3. Three distinctions that must survive

The revision requires that three distinctions survive in the record. They are reproduced verbatim, in order, with nothing added inside the quotation [V]:

> - **What is established:** the configured analysis frequency and the frequency passed to the source.
> - **What is not established:** an independent field-level verification of the spectral content. That would require the missing arrays.
> - **What remains unverified:** the accuracy of the logged propagation-constant estimates.

The refit in §4 bears on the first of these only.

## 4. The historical refit

**Method.** The calculation is the reviewer's own construction [V]:

> "What may now be done": the eight logged beta values may participate in a frequency-normalised historical refit. "Recalculate effective permittivity using the source-established frequency: eps_eff = (beta c / (2 pi f_0))^2. Use the logged beta values as inputs, not reconstructed frequencies."

Concretely, per run: `c0 = 299792458.0` m/s (`emfit/materials.py:77`); `f0` parsed from that run's banner and asserted identical across all nine; `beta` taken from the run's primary fit `loss_fit`; then eps_eff = (beta·c0/(2π·f0))². Header lines as printed by the run [V]:

```
c0 = 299792458.0 m/s  # emfit/materials.py:77
f0 = 5827786408.327289 Hz  (5.827786 GHz), parsed from every banner: 9/9 logs agree exactly
k0 = 122.1413713289042 rad/m
```

`k0` is printed for reference; no step of the refit uses it.

**Why the primary fit is used [I].** `loss_fit` is the n_wave=1 stage: the model then carries one travelling wave only, and `emfit/ports.py` documents the fitted `backward` amplitude as "zero at `n_wave=1`", so that stage cannot represent a reflected component. `loss_fit_two` is the n_wave=2 stage, whose model admits a backward wave of complex amplitude — a richer model able to absorb a reflected component, i.e. a sensitivity variant. Both stages are tabulated; the n_wave=2 columns are a sensitivity check and explicitly not an error bar. Their disagreement with the primary stage, expressed as `d_eps_ppm`, spans −74.6 to +22.7 ppm across the nine records [V], which is thousands of times smaller than the excesses tabulated below (1,945 to 16,189 ppm) [I]. The choice of stage is therefore not load-bearing for any statement in this record.

In both tables `-` means the key is absent from that run's manifest and log; nothing is inferred from its absence [V].

**Table A — the eight sweep runs (configured eps_r = 1.0) [V]:**

| run | strip | pml | n_clean | ny | nz | beta (n_wave=1) | eps_eff (n_wave=1) | beta (n_wave=2) | eps_eff (n_wave=2) | d_eps_ppm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| stripw-8 | 8 | - | 18 | 56 | 33 | 123.12608612401942 | 1.016189178 | 123.12244041691741 | 1.016129001 | -59.22 |
| stripw-16 | 16 | - | 18 | 64 | 33 | 123.08190932203452 | 1.015460106 | 123.07762543460807 | 1.015389420 | -69.61 |
| stripw-24 | 24 | - | 18 | 72 | 33 | 123.05739124160782 | 1.015055584 | 123.05280171083758 | 1.014979871 | -74.59 |
| stripw-12-pml12 | 12 | 12 | 18 | 72 | 33 | 122.9472899242772 | 1.013240025 | 122.94782089200802 | 1.013248777 | +8.64 |
| stripw-12-nc24 | 12 | 6 | 24 | 72 | 33 | 122.60196100704633 | 1.007556131 | 122.59860262386037 | 1.007500933 | -54.78 |
| stripw-12-nc30 | 12 | 6 | 30 | 84 | 33 | 122.46032975587906 | 1.005229594 | 122.45733988628095 | 1.005180509 | -48.83 |
| pec-sidewall-nc18 | 12 | 6 | 18 | 48 | 33 | 122.26007898706426 | 1.001944719 | 122.26146636331683 | 1.001967459 | +22.70 |
| mesh-k12-nc18 | 12 | 6 | 18 | 120 | 66 | 123.07059259380901 | 1.015273382 | 123.06632791609292 | 1.015203020 | -69.30 |

**Table B — the homogeneous fill control, not part of the clearance sweep (configured eps_r = 4.4) [V]:**

| run | strip | pml | n_clean | ny | nz | beta (n_wave=1) | eps_eff (n_wave=1) | beta (n_wave=2) | eps_eff (n_wave=2) | d_eps_ppm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| homog-fill-box60 (ctrl) | 12 | 6 | - | 60 | 33 | 257.1279497014513 | 4.431726907 | 257.12453243282835 | 4.431609111 | -26.58 |

**Observation on the control [V].** Its re-derived eps_eff sits +7210.7 ppm (n_wave=1) and +7183.9 ppm (n_wave=2) above the configured eps_r = 4.4. This is printed, not gated: a 7211 ppm offset is the control's finding, and no tolerance here is set wide to admit it.

**Excess over unity** — 1e6·(eps_eff − 1), ppm, for both fit stages [V]:

```
  stripw-8                 +16189 ppm (n_wave=1)     +16129 ppm (n_wave=2)
  stripw-16                +15460 ppm (n_wave=1)     +15389 ppm (n_wave=2)
  stripw-24                +15056 ppm (n_wave=1)     +14980 ppm (n_wave=2)
  stripw-12-pml12          +13240 ppm (n_wave=1)     +13249 ppm (n_wave=2)
  stripw-12-nc24            +7556 ppm (n_wave=1)      +7501 ppm (n_wave=2)
  stripw-12-nc30            +5230 ppm (n_wave=1)      +5181 ppm (n_wave=2)
  pec-sidewall-nc18         +1945 ppm (n_wave=1)      +1967 ppm (n_wave=2)
  mesh-k12-nc18            +15273 ppm (n_wave=1)     +15203 ppm (n_wave=2)
```

Every value in Tables A and B carries the reviewer's label [V]:

> "Label the resulting values: `LOG_REPORTED_CONFIG_NORMALISED`. They are historical computational results, not independently reprocessed field measurements."

The tables above are therefore a normalisation of logged numbers and are to be cited as such.

**Reproduction.** `python3 tools/host/box/campaign_b_refit.py`, from the repository root — standard library only, exit 0 — prints the header, both tables, the excess block and a CHECKS block [V]. The tables are produced by parsing the committed run logs rather than by reading any stored number, and the script's own self-check fails loudly if a parsed value stops matching what the nine logs are recorded as yielding. Perturbing `beta` in a copy of the script by +1.0 (123.12608612401942 → 124.12608612401942) moved eps_eff from 1.016189178 to 1.032762690, moved d_eps_ppm from −59.22 to −16106.01, and tripped that self-check with `SELF-CHECK FAILED`, exit 1 [V]. The numbers therefore track the committed files, not the code.

**Limit on what this reopens [V]:**

> "This partially reopens the Q1/Q3 analysis. It does not restore the missing numerical evidence."

## 5. What the refit cannot support

It cannot be described as a recovered measurement campaign or as an independently validated clearance result. The ruling is explicit [V]:

> "The refit must not be described as a recovered measurement campaign or as an independently validated clearance result."

It cannot support a clearance plateau: the eight runs are not a single-factor sweep. Every confound visible in the manifests is named here [V]:

- **n_clean** is 18, 24 and 30 across the sweep, but the three n_clean = 18 points are not replicates. stripw-12-pml12 has `n_pml` = 12 where stripw-12-nc24 and stripw-12-nc30 have 6; pec-sidewall-nc18 carries a lateral PEC wall with ny = 48; mesh-k12-nc18 runs ny = 120, nz = 66, acc = 2700, warm = 4800 and n_sub = 12 where the strip runs use acc = 1350 and warm = 2400 and carry no n_sub key.
- **The strip series 8/16/24** carries no `n_pml` key at all, and its ny rises 56 → 64 → 72 as strip rises 8 → 16 → 24: the strip comparison changes the transverse domain size at the same time.
- **The n_clean trend** (excess over unity 16,189 → 7,556 → 5,230 ppm for nc18 → nc24 → nc30) is a describable monotone decline, not a plateau, and it is confounded at every step: the nc18 end of that comparison is stripw-8, which differs in strip (8 against 12), in ny (56 against 72) and carries no `n_pml` key, while nc24 → nc30 also changes ny (72 → 84).
- **The estimator is unvalidated** in the sense set out in §6: agreement between the two fit stages is not independent evidence, and nothing here tests whether the logged propagation constants are unbiased or physically correct.
- **The log-reported betas are not re-derivable** from committed data: no raw array survives for any Campaign B run, so the input to the normalisation is a logged number that cannot be regenerated. That is the closure finding, and the frequency recovery does not change it.

## 6. A separate account of the shared-estimator limitation

The reviewer's condition is confirmed at source, and the confirmation is that there is one estimator implementation [V]: `emfit/ports.py:980` defines `class LineFit`; `emfit/ports.py:1058` defines `def fit_line(z, v, n_wave=1) -> LineFit`; and both fit stages are produced from a single study body at `emfit/studies.py:4444-4445` — `loss_fit = fit_line(station_x, v_stations, n_wave=1)` and `loss_fit_two = fit_line(station_x, v_stations, n_wave=2)`.

The ruling [V]:

> The shared LineFit implementation means agreement between Campaign A and Campaign B does not independently validate the propagation-constant estimator. "The campaigns may have different solvers and different configurations, but they share an important source of systematic error: their estimator." A frequency-normalised historical refit "can describe what that estimator reported across the clearance configurations. It cannot establish that the resulting propagation constants are unbiased or physically correct." "The far-window estimator remains an alternative requiring independent validation."

Two consequences follow, and neither is a criticism of the estimator — they are statements about the evidence that exists:

1. The two fit stages tabulated in §4 are two model choices from one implementation. Their agreement bounds model dependence; it is not independent evidence about the estimator itself.
2. Cross-campaign agreement is not independent estimator validation either, because Campaign A and Campaign B call the same implementation. They may have different solvers and different configurations and still share this systematic error.

The far-window estimator remains an alternative requiring independent validation, and nothing in this record supplies that validation.

## 7. Requirements for a successor, and the structural defect

The seven requirements are reproduced verbatim, numbered as given. Paraphrase at this point would itself be a provenance defect [V]:

> "A new plan should have its own locked pre-registration covering:
> 1. Independently established excitation and analysis frequencies.
> 2. Effective geometry and solver configuration.
> 3. The propagation-constant estimator and fitting window.
> 4. The clearances to be compared.
> 5. The numerical acceptance criteria.
> 6. Mandatory preservation of raw arrays, run logs, manifests and hashes.
> 7. Verification that the recorded results can be regenerated from the preserved arrays."

The reviewer also clarified item 1 in the light of the frequency recovery [V]:

> item 1 now has a partially satisfied historical evidence path through the source configuration and run logs. A future campaign must still record its frequency explicitly in its own manifest.

And stated the structural fix [V]:

> The provenance defect must be fixed structurally. No numerical output should exist only in a log while its underlying data are written to an ignored scratch directory.

Three structural defects are visible in the preserved runs [V]:

1. `.gitignore:36` excludes `temp/`, so a dump written to shared scratch is unversionable by path.
2. `.gitignore:66` excludes `*.npz`, so the same dump is unversionable by extension as well. Together these two rules make the historical loss a property of the repository configuration rather than an accident of one careless run.
3. The manifests declare what they cannot vouch for. In all eight producing runs the verdict block reads `{"measured": null, "note": "", "passed": null}` — a field present, empty and unusable. The control is the exception and shows the schema drifting: its verdict block is not null but reads measured 2.100669675 with passed false, and its configuration records `n_strip` with no `n_clean` key at all.

## 8. Authorisations granted and withheld

The reviewer's authorisation list, verbatim [V]:

> "I authorize: 1. Writing the Campaign B closure record, incorporating the frequency recovery and its limitations. 2. A historical frequency-normalised refit of the eight surviving log-reported beta values. 3. A separate account of the shared-estimator limitation. 4. Preparation of a new locked pre-registration for any future numerical solves."
> "I do **not** authorize new solves under this ruling."
> "The refit must not be described as a recovered measurement campaign or as an independently validated clearance result."

Item 4 authorises preparation only. No new solve is authorised under this ruling: this document executes item 1 and, in §4, item 2, and §6 is item 3.

## 9. Status table

Reproduced verbatim, all eight rows in the order given [V]; the separator row is Markdown formatting, not part of the quotation:

| Item | Status |
| --- | --- |
| Campaign B configured frequency | RECOVERED |
| Campaign B original field arrays | LOST |
| Historical beta values | PRESERVED IN LOGS |
| Frequency-normalised historical refit | AUTHORIZED |
| Independent estimator validation | NOT ESTABLISHED |
| Clearance plateau | NOT ESTABLISHED |
| C9 gate | OPEN |
| New solver campaign | Requires new locked pre-registration |

## 10. Traceability

**Commits [U].** The session record names two commits: `48be991` (provenance recovery record created) and `6201c60` (frequency-recovery route corrected). This container has no git binary, so this document did not verify them and could not have. They are recorded as unverified rather than asserted.

**Artefacts [V].**

- `tools/host/box/campaign_b_refit.py` — 250 lines, 11,339 bytes, sha256 `7777a225b5bc062d96db1b1f7872a1c120fdf6a4dd96e9df9d68f7ac1314bfc9`.
- `docs/analysis/campaign_b_provenance_recovery.md` — 207 lines, 27,268 bytes, sha256 `c3a1560fc8db95274b991c25e209847c6e1b156599fc58f77b7981df3f85c681`.
- `solves/`, two correct counts: restricted to the twelve run directories, each holding exactly `MANIFEST.json` and `run.log`, the tree is 12 directories / 24 files / 1,685,749 bytes; including the two non-run directories `legacy/` and `specs/` the whole tree is 14 directories / 112 files / 1,922,628 bytes.

**Log-to-manifest integrity [V].** For each run, the sha256 of `run.log` against the sha256 recorded in its `MANIFEST` `outputs[]` entry:

| run directory | run.log sha256 (first 12 hex) | MANIFEST outputs[] sha256 (first 12 hex) | verdict |
| --- | --- | --- | --- |
| `20261127T162959Z-box3d-stripw-8` | `ab48fd1ad729` | `ab48fd1ad729` | MATCH |
| `20261127T165558Z-box3d-stripw-16` | `55ed49c07988` | `55ed49c07988` | MATCH |
| `20261127T172728Z-box3d-stripw-24` | `b4a270efda70` | `b4a270efda70` | MATCH |
| `20261127T180218Z-box3d-stripw-12-pml12` | `29d5e6b8a783` | `29d5e6b8a783` | MATCH |
| `20261127T190246Z-box3d-stripw-12-nc24` | `85f7aa6d09f9` | `85f7aa6d09f9` | MATCH |
| `20261127T193316Z-box3d-stripw-12-nc30` | `0dfc01a845e8` | `0dfc01a845e8` | MATCH |
| `20261127T220932Z-box3d-pec-sidewall-nc18` | `d9d8b3cd2f41` | `d9d8b3cd2f41` | MATCH |
| `20261127T231239Z-box3d-mesh-k12-nc18` | `60512965b538` | `60512965b538` | MATCH |
| `20261127T105915Z-box3d-homog-fill-box60` | `a62ddc3322d2` | `a62ddc3322d2` | MATCH |

All nine match — MATCHCOUNT 9 of 9 — and no manifest was unparseable.

The reviewer closes [V]:

> "We have recovered enough information to make better use of the surviving Campaign B records. We have not recovered the campaign itself."

> "That is progress, and it deserves to be recorded accurately. Neither discarding usable evidence nor promoting incomplete evidence would serve EMFIT."

> "**The next deliverable should be the Campaign B closure and historical refit record. No new solver expenditure is justified until that analysis is complete.**"
