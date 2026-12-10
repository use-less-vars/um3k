# P1 - TE evidence pack (extraction only, no analysis)

Prepared 2026-12-10 for the six open questions in `.thoughtmachine/working_docs/p1_te_handoff.json`; sources at commits 7a8d0b9 and 6bc9f08 on branch sparams/one-port-contract.

WHAT THIS IS: verbatim extractions, every block cited by file and line range, nothing paraphrased or corrected, long lines stay long.

WHAT THIS IS NOT: analysis; makes no new claims, computes nothing, rules on nothing; where two blocks contradict, both are printed.

Question to section map:

- Q1 -> sections 1, 2, 3, 4
- Q2 -> section 5 (brief corrections, not ledger errors, no arithmetic)
- Q3 -> section 6 (prereg 13-17)
- Q4 -> sections 7, 8, 9
- Q5 -> sections 8, 10, 11

Section 12 records what is not available and why one question cannot be settled from the receipt.

## 1. T_RELEVANCE - the frozen text's own derivation and reconciliation flag

Source: docs/analysis/p1_spatial_2beta_prereg.md lines 206-215 (section 12, verbatim)

## 12. `T_RELEVANCE` — provenance and a reconciliation flag

`T_RELEVANCE = 1426e-6` (1426 ppm) is the campaign's **recorded** whole-record versus far-window β discrepancy, and it is kept as the frozen bar.

**RECORDED HONESTLY:** the arithmetic from the two committed numbers does **not** reproduce 1426 ppm. With `β_whole = 129.80678390351662` rad/m and `β_far = 129.625592238` rad/m, the difference is `0.1811916655` rad/m, which is **1397.8 ppm relative to β_far** and **1395.9 ppm relative to β_whole**.

The frozen threshold is kept at the **larger** 1426 ppm figure. That can only make the bar **stricter**, never looser: a line that clears 1426 ppm would also clear 1397.8 ppm, but not conversely. Changing it now — after the ledger figure is known and before the answer — would be a protocol violation and is not done. Instead, **the run MUST print both recomputed figures in its receipt** (`discrepancy_recompute.beta_whole`, `beta_far`, `ppm_vs_far`, `ppm_vs_whole`, `T_RELEVANCE_ppm`) so that the gap between 1426 and 1397.8 is on the record from the first run rather than discovered later.

**Flagged to the TE:** a documentation inconsistency in the source ledger. It is to be fixed upstream in the ledger, **not** by editing `T_RELEVANCE` here.


## 2. T_RELEVANCE - the constant as it exists in code, with its comment

Source: tools/host/c9/spatial_2beta.py lines 96-140 (verbatim)

                            # carry no decay information, so including them would
                            # flatten the slope towards zero.

#: (b) the JOINT fit models the near-port evanescent confound explicitly (F2):
#: u = Gamma+ exp(+i k x) + Gamma- exp(-i k x) + c_ev exp(-kappa x).  kappa is
#: nonlinear, so it is searched on a log grid and then refined; the grid spans
#: every decay length the station span can resolve (50 mm down to 0.5 mm).
KAPPA_MIN = 20.0
KAPPA_MAX = 2000.0
KAPPA_GRID = 60             # log-spaced kappa starting points on [MIN, MAX]

#: Fixed seed for null_ensemble (F3).  Same seed => bitwise-identical p, and S6
#: asserts exactly that, so this constant is a reproducibility anchor.
NULL_SEED = 20261

#: Outcomes.  T_RELEVANCE = 1426 ppm: the whole-record-versus-far-window beta
#: discrepancy is 1426 ppm, so a 2beta ripple of that size or more is large
#: enough to matter against the discrepancy this analysis exists to explain.
T_RELEVANCE = 1426e-6

#: Section 12 reconciliation: the LEDGER's whole-record beta, quoted here only so
#: the run can reprint the discrepancy arithmetic next to the bar it set.  It is
#: NOT used to decide anything, and T_RELEVANCE above is NOT edited to match it -
#: 1426 ppm stays the frozen bar, which can only make the test stricter.
BETA_WHOLE_LEDGER = 129.80678390351662

#: Section 15 reproduction gates - the frozen reference values the receipt's
#: selftest.gates block is measured against.  None of these is fitted here.
GATE_FAR_SPAN_M = 0.03973333333333333       # 149 * 2.6666666666666667e-04 m
GATE_BETA_FAR = 129.625592238               # c6 section 3.6, to printed digits
GATE_ALPHA_FAR = 0.746013241                # c6 section 3.6, to printed digits
GATE_DIGITS = 9                             # decimals quoted in c6 section 3.6
GATE_SHA256_PRIMARY = ("0181496b2dff443c33cd881d5d6e7101d67720659cfdb4bfa07"
                       "8094818121880")       # section 5 table row for the primary
GATE_MANIFEST_X_FIRST = 18                  # section 6: manifest axis 18+arange(406)

P_CUT = 0.01                # empirical p-value cut (null_ensemble) for DETECTED
Q_HOLD = 10.0               # (a) holds if Q >= this
Q_FAIL = 3.0                # (a) fails if Q < this

SIGMA_AMP_NOISE = 2.4e-4    # S6 only: far-window rms log-amplitude residual
A_NEAR_NOISE = 3.0e-2       # S6 only: near-port noise amplitude scale
KAPPA_NOISE = 200.0         # S6 only: near-port noise decay, 1/m

#: Four-way names for (b), decided in this order - see decide_b().

## 3. The recompute that the frozen text says must be printed

Source: tools/host/c9/spatial_2beta.py lines 1071-1086 (verbatim)

def discrepancy_recompute(fit):
    """Section 12: reprint the whole-record versus far-window beta arithmetic.

    The ledger's 1426 ppm does not come out of the two quoted betas; the
    recomputed figures are reported verbatim next to the frozen bar so the gap
    is on the record from the first run.  Nothing here decides anything and
    T_RELEVANCE is not touched.
    """
    beta_far = float(fit["beta"])
    diff = float(BETA_WHOLE_LEDGER) - beta_far
    return dict(beta_whole=float(BETA_WHOLE_LEDGER), beta_far=beta_far,
                ppm_vs_far=float(diff / beta_far * 1e6),
                ppm_vs_whole=float(diff / float(BETA_WHOLE_LEDGER) * 1e6),
                T_RELEVANCE_ppm=float(T_RELEVANCE * 1e6))



## 4. Where the two beta values and the 1397.8 ppm figure come from

Source: docs/analysis/c6_estimator_benchmark.md lines 194-200 (verbatim)

| estimator | stations | beta_est | residual rms | residual p95 | cond |
|---|---|---|---|---|---|
| `study_beta` | 406 | 129.806783904 | **2.968e-02** | 5.291e-02 | 1.074 |
| `beta_far` | 150 | 129.625592238 | 2.446e-04 | 4.252e-04 | 86.6 |

Gap between them: 0.181191665 rad/m = 0.13978 % (1397.8 ppm of `beta_far`).


Source: docs/Q3_WINDOWED_REFIT.md lines 68-80 (verbatim)

| nc30 | 128.9252 | 128.9349 | 128.9479 | 128.9684 | 128.9977 | 129.1516 |
| nc45 | 128.8974 | 128.9152 | 128.9350 | 128.9604 | 128.9869 | 129.1172 |
| nc60 | 128.9546 | 128.9697 | 128.9828 | 128.9968 | 129.0061 | 129.1022 |

The 100 / 150 / 200 columns in the base box are 129.6214 / 129.6252 / 129.6270 - a spread of **14 ppm** across a doubling of the window length. Over the same cells the fit's own sigma is 4e-4 ... 1.3e-3 rad/m (4-10 ppm). So the pure-propagation region is a clean, consistent two-wave field with beta reproducible to ~10 ppm.

The whole-record value, 129.8105, differs from it by **+1426 ppm**, which is about nine times the whole-record sigma (0.0085 rad/m). That is a systematic, not a fluctuation.

The same statement holds in every box. Adding the near-port stations (n_win 150 -> 406) raises beta by:

| box | delta beta (rad/m) | relative (ppm) |
|---|---|---|
| xbase | +0.1853 | +1430 |

## 5. F-1, F-2 and F-3 - what these three items actually are

Source: docs/analysis/p1_spatial_2beta_prereg.md lines 20-41 (front matter B, verbatim)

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


## 6. The frozen decision text - sections 13, 14, 15, 16 and 17

Source: docs/analysis/p1_spatial_2beta_prereg.md lines 216-299 (verbatim, unedited)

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


## 7. The +/- 2 beta basis - how G+ and G- are separately recovered

Source: tools/host/c9/spatial_2beta.py lines 300-364 (verbatim)

def line_amplitude(x, u, k, w=None):
    """Complex least squares of u onto the real basis {cos(k x), sin(k x)}.

    u = a cos(k x) + b sin(k x), a and b COMPLEX: this is two independent REAL
    least-squares problems - one on Re u, one on Im u - sharing the same real
    design matrix (and the same weights).

    The two physical lines are separated with the exact identity

        G+ exp(+i k x) + G- exp(-i k x)
            = (G+ + G-) cos(k x) + i (G+ - G-) sin(k x),

    i.e. a = G+ + G- and b = i (G+ - G-), inverted as

        G+ = (a - i b) / 2,        G- = (a + i b) / 2.

    A single-sign line therefore feeds BOTH basis functions with equal weight,
    and |G+| - not sqrt(|a|^2 + |b|^2) - is the physical amplitude of
    exp(+i k x): no sqrt(2) appears anywhere in this file.  amp_pos = |G+| is
    the downstream statistic, because under the pinned convention a reflection
    lives at +2*beta.  amp_neg = |G-| is reported beside it: a
    negative-frequency line is NOT a reflection, and the pair is what
    separates "one line at the right frequency" from "one line at the wrong
    frequency".  amp_abs = sqrt((|a|^2+|b|^2)/2) is the direction-free
    amplitude an unconstrained cos/sin pair gives; it is kept for comparison
    only.
    """
    x = np.asarray(x, dtype=float).ravel()
    u = np.asarray(u, dtype=complex).ravel()
    design = np.column_stack([np.cos(k * x), np.sin(k * x)])
    if w is None:
        dw, uw = design, u
    else:
        sw = np.sqrt(np.asarray(w, dtype=float).ravel())
        dw = design * sw[:, None]
        uw = u * sw
    c_re, _r1, _k1, _s1 = np.linalg.lstsq(dw, uw.real, rcond=None)
    c_im, _r2, _k2, _s2 = np.linalg.lstsq(dw, uw.imag, rcond=None)
    a_coef = complex(c_re[0], c_im[0])
    b_coef = complex(c_re[1], c_im[1])
    g_pos = 0.5 * (a_coef - 1j * b_coef)
    g_neg = 0.5 * (a_coef + 1j * b_coef)
    return dict(a=a_coef.real, b=b_coef.real, c=a_coef.imag, d=b_coef.imag,
                p=g_pos.real, q=g_pos.imag, r=g_neg.real, s=g_neg.imag,
                amp_pos=float(abs(g_pos)), amp_neg=float(abs(g_neg)),
                amp_abs=float(np.sqrt(0.5 * (abs(a_coef) ** 2
                                             + abs(b_coef) ** 2))))


def _kappa_solve(x, ck, sk, yr, yi, kappa):
    """Linear part of the joint model at a FIXED kappa.

    Real three-column design [cos(k x), sin(k x), exp(-kappa x)], shared by
    Re u and Im u (one design, two right-hand sides).  Returns the three
    stacked complex coefficients, the total residual sum of squares over both
    parts, and the design matrix (the covariance of G+ needs it).
    """
    design = np.column_stack([ck, sk, np.exp(-kappa * x)])
    coef, _res, _rk, _sv = np.linalg.lstsq(design,
                                           np.column_stack([yr, yi]),
                                           rcond=None)
    rr = yr - design @ coef[:, 0]
    ri = yi - design @ coef[:, 1]
    rss = float(rr @ rr + ri @ ri)
    return coef[:, 0] + 1j * coef[:, 1], rss, design

## 8. The joint fit - model equation, design matrix and the kappa search

Source: tools/host/c9/spatial_2beta.py lines 367-460 (verbatim)

def joint_line(x, u, k, kappa=None):
    """Joint fit u = G+ exp(+i k x) + G- exp(-i k x) + c_ev exp(-kappa x).

    The near-port evanescent term is a FREE column of the model (F2), so
    spectral leakage from it is absorbed instead of being read as a 2*beta
    line - that leakage is what S3/S3b quantify and what the sensitivity floor
    carries.  kappa is nonlinear: it is searched on KAPPA_GRID log-spaced
    points over [KAPPA_MIN, KAPPA_MAX] and then refined by golden section in
    log(kappa) on the bracketing neighbours until the bracket is 1e-6 wide.

    G+ is the +k (reflection) amplitude, G- its negative-frequency partner,
    c_ev the evanescent coefficient.  sigma_gamma is the least-squares
    standard error of Re/Im G+ from V = sigma^2 (X'X)^-1 with
    sigma^2 = rss/(2n - 6).  rms_resid_one_term is the residual of the same
    data on the two-column (no evanescent) model, reported so the improvement
    from the third column is visible.  kappa_at_boundary reports that the rms
    minimum sits ON the first or last grid point, i.e. the data want a decay
    outside [KAPPA_MIN, KAPPA_MAX] and the grid - not the data - ended the
    search; kappa_grid_edge names that edge, kappa_bracket is the refinement
    bracket and kappa_at_grid_min_index says it was the slow-decay edge.

    Never raises: failure comes back as ok=False with why set.
    """
    out = dict(ok=False, why="", n=0, kappa_hat=None, kappa_profile=None,
               kappa_at_boundary=False, kappa_grid_edge=None,
               kappa_bracket=None, kappa_at_grid_min_index=False,
               gamma_abs=None, gamma_re=None, gamma_im=None, amp_neg=None,
               c_ev_re=None, c_ev_im=None, sigma_gamma=None,
               rms_resid=None, rms_resid_one_term=None)
    try:
        x = np.asarray(x, dtype=float).ravel()
        u = np.asarray(u, dtype=complex).ravel()
        n = int(x.size)
        out["n"] = n
        if n != int(u.size):
            out["why"] = ("joint_line: x and u have different lengths "
                          "(%d vs %d)" % (n, u.size))
            return out
        if n < 5:
            out["why"] = ("joint_line: %d stations is too few for a 3-term "
                          "joint fit" % n)
            return out

        ck = np.cos(k * x)
        sk = np.sin(k * x)
        yr = np.asarray(u.real, dtype=float)
        yi = np.asarray(u.imag, dtype=float)

        if kappa is None:
            kappas = np.geomspace(KAPPA_MIN, KAPPA_MAX, KAPPA_GRID)
            rms = np.empty(KAPPA_GRID, dtype=float)
            for i in range(KAPPA_GRID):
                _c, rss, _d = _kappa_solve(x, ck, sk, yr, yi, float(kappas[i]))
                rms[i] = np.sqrt(rss / (2.0 * n))
            i0 = int(np.argmin(rms))
            out["kappa_profile"] = [(float(kappas[i]), float(rms[i]))
                                    for i in range(KAPPA_GRID)]
            lo_i = max(i0 - 1, 0)
            hi_i = min(i0 + 1, KAPPA_GRID - 1)
            kappa_hat = float(kappas[i0])
            out["kappa_bracket"] = [float(kappas[lo_i]), float(kappas[hi_i])]
            out["kappa_at_grid_min_index"] = bool(i0 == 0)
            out["kappa_at_boundary"] = bool(i0 == 0 or i0 == KAPPA_GRID - 1)
            if out["kappa_at_boundary"]:
                out["kappa_grid_edge"] = float(kappas[i0])
            if hi_i > lo_i:
                gr = (np.sqrt(5.0) - 1.0) / 2.0
                lA = float(np.log(kappas[lo_i]))
                hB = float(np.log(kappas[hi_i]))
                c1 = hB - gr * (hB - lA)
                c2 = lA + gr * (hB - lA)
                _c, f1, _d = _kappa_solve(x, ck, sk, yr, yi, float(np.exp(c1)))
                _c, f2, _d = _kappa_solve(x, ck, sk, yr, yi, float(np.exp(c2)))
                while abs(hB - lA) > 1e-6:
                    if f1 < f2:
                        hB, c2, f2 = c2, c1, f1
                        c1 = hB - gr * (hB - lA)
                        _c, f1, _d = _kappa_solve(x, ck, sk, yr, yi,
                                                  float(np.exp(c1)))
                    else:
                        lA, c1, f1 = c1, c2, f2
                        c2 = lA + gr * (hB - lA)
                        _c, f2, _d = _kappa_solve(x, ck, sk, yr, yi,
                                                  float(np.exp(c2)))
                kappa_hat = float(np.exp(0.5 * (lA + hB)))
            c3, rss, design = _kappa_solve(x, ck, sk, yr, yi, kappa_hat)
        else:
            kappa_hat = float(kappa)
            c3, rss, design = _kappa_solve(x, ck, sk, yr, yi, kappa_hat)

        g_pos = 0.5 * (c3[0] - 1j * c3[1])
        g_neg = 0.5 * (c3[0] + 1j * c3[1])

        dof = 2 * n - 6

## 9. Which significance IS emitted, and for which amplitude

Source: tools/host/c9/spatial_2beta.py lines 460-492 (verbatim)

        dof = 2 * n - 6
        sig2 = (rss / dof) if dof > 0 else float("nan")
        v00 = float("nan")
        v11 = float("nan")
        if np.isfinite(sig2):
            xtx_inv = np.linalg.pinv(design.T @ design)
            v00 = float(sig2 * xtx_inv[0, 0])
            v11 = float(sig2 * xtx_inv[1, 1])
        sig_gam = np.sqrt((v00 + v11) / 4.0) if np.isfinite(v00 + v11) \
            else float("nan")

        d1 = np.column_stack([ck, sk])
        co1, _r1, _k1, _s1 = np.linalg.lstsq(d1,
                                             np.column_stack([yr, yi]),
                                             rcond=None)

        rr1 = yr - d1 @ co1[:, 0]
        ri1 = yi - d1 @ co1[:, 1]
        rss1 = float(rr1 @ rr1 + ri1 @ ri1)

        out.update(ok=True, why="", kappa_hat=kappa_hat,
                   gamma_abs=float(abs(g_pos)), gamma_re=float(g_pos.real),
                   gamma_im=float(g_pos.imag), amp_neg=float(abs(g_neg)),
                   c_ev_re=float(c3[2].real), c_ev_im=float(c3[2].imag),
                   sigma_gamma=float(sig_gam),
                   rms_resid=float(np.sqrt(rss / (2.0 * n))),
                   rms_resid_one_term=float(np.sqrt(rss1 / (2.0 * n))))
        return out
    except Exception as exc:                                  # noqa: BLE001
        out["ok"] = False
        out["why"] = ("joint_line failed: %s: %s"
                      % (type(exc).__name__, exc))
        return out

## 10. The concentration bin means, the Q ratio and the decay length

Source: tools/host/c9/spatial_2beta.py lines 634-681 (verbatim)

# --------------------------------------------------------- (a) concentration
def concentration(x, u):
    """Pre-declared bins, the Q ratio, and the log|u| decay length."""
    x = np.asarray(x, dtype=float)
    au = np.abs(np.asarray(u, dtype=complex))
    bins = []
    for i, (lo, hi) in enumerate(BINS_M):
        last = (i == len(BINS_M) - 1)
        m = (x >= lo) & ((x <= hi) if last else (x < hi))
        sel = au[m]
        bins.append(dict(lo=lo, hi=hi, n=int(sel.size),
                         mean=float(np.mean(sel)) if sel.size else float("nan"),
                         median=float(np.median(sel)) if sel.size else float("nan")))

    near, far_ = bins[0]["mean"], bins[-1]["mean"]
    if not np.isfinite(near) or not np.isfinite(far_) or far_ <= 0.0:
        q = float("inf") if near > 0.0 else float("nan")
        q_reason = "bin 1 or bin 4 mean |u| is undefined/zero"
    else:
        q = near / far_
        q_reason = ""

    nblk = au.size // BLOCK
    bx = np.array([float(np.mean(x[i * BLOCK:(i + 1) * BLOCK])) for i in range(nblk)])
    bv = np.array([float(np.mean(au[i * BLOCK:(i + 1) * BLOCK])) for i in range(nblk)])
    sel = bv > DECAY_ABOVE_FACTOR * far_ if far_ > 0.0 else np.zeros(nblk, bool)
    decay, decay_reason = None, ""
    if far_ <= 0.0:
        decay_reason = "last-bin mean |u| is zero, so no block can exceed 3x it"
    elif int(sel.sum()) < 2:
        decay_reason = ("only %d of %d %d-station blocks exceed 3x the last-bin "
                        "mean |u| (%.3e): |u| is not decaying into the far "
                        "window, so there is no decay length to report"
                        % (int(sel.sum()), nblk, BLOCK, far_))
    else:
        _a, slope, _se, _res = fw.lsq_line(bx[sel], np.log(bv[sel]))
        # log|u| = -b*x  =>  the decay length is 1/b = -1/slope.  A DECAYING
        # |u| therefore has a NEGATIVE slope, so the guard must reject
        # slope >= 0; asking for slope > 0 asked for a growing |u|.
        if not np.isfinite(slope) or slope >= 0.0:
            decay_reason = ("log(mean|u|) vs x slope %+.6e is not negative and "
                            "finite, so |u| does not decay with x" % slope)
        else:
            decay = -1.0 / slope

    return dict(bins=bins, Q=float(q), Q_reason=q_reason,
                n_blocks=int(nblk), n_selected=int(sel.sum()),
                decay_length_m=decay, decay_reason=decay_reason,

## 11. The decay-length sign convention - frozen text versus amended code

Source: docs/analysis/p1_spatial_2beta_prereg.md lines 70-78 (frozen text, verbatim)


```
Q = mean(|u| in bin 1) / mean(|u| in bin 4)
```

Decision: **`A_HOLDS`** if `Q >= Q_HOLD = 10.0`; **`A_FAILS`** if `Q <= Q_FAIL = 3.0`; otherwise **`A_INCONCLUSIVE`**. A fitted decay length is also reported alongside Q: a straight-line fit of `log(mean|u|)` against x over `BLOCK = 10`-station blocks, restricted to blocks whose mean `|u|` exceeds 3× the last-bin mean, with `decay_length_m = 1/slope`. It is descriptive and does **not** enter the decision. If no block qualifies, or the slope is not positive and finite, the script reports **no decay length** together with a reason string — in that case the decay length is **UNKNOWN** for that capture and the reason is carried verbatim. This is the one number in the schema that may legitimately be absent; it is never guessed and never back-filled.

**Test (b) — absence of a 2β line.** Statistic `gamma_abs` from the joint fit of section 7 (plus its empirical p-value). Four-way decision in the fixed order of section 11.


Source: docs/analysis/p1_spatial_2beta_prereg.md lines 350-361 (AMENDMENT A.3, verbatim)

### A.3 Defect 2 — inverted decay-length sign

`concentration()` guarded `slope <= 0.0` as a failure and computed `decay = 1.0/slope`. A **decaying** `|u|` has `log|u|` slope **negative**, so the guard rejected exactly the case it exists to accept, and `1/slope` carried the same sign error.

The v2 smoke run actually hit this. It reported `decay_length_m` null with reason

```
log(mean|u|) vs x slope -7.645889e+01 is not positive and finite, so |u| does not decay with x
```

i.e. it discarded a genuine decay. **Fix (v2.1):** the failure condition is now `slope >= 0.0` and the decay length is `-1.0/slope`. The discarded value was `1/76.45889 = 1.30789e-02` m.


## 12. What is not in this pack

- sigma_gamma is the LS uncertainty of G+ only (section 9); the published 5.96 sigma is gamma_abs/sigma_gamma, and the p-value comes separately from the null ensemble.
- NO uncertainty is emitted for G- (amp_neg, aliased into the receipt as gamma_neg), so the receipt supports a statement about MAGNITUDE only and none about SIGNIFICANCE; the two amplitudes are 3.421743753572897e-04 and 1.9400680386591354e-04, ratio 0.5670, which nothing in the receipt converts into a detection.
- The complex values of G+ and G- are not both emitted (gamma_re/gamma_im are G+'s real and imaginary parts, G- appears only as a modulus), so a Hermitian-vs-travelling decomposition cannot be performed from the receipt.
- The section-6 text is the FROZEN letter, and the amendment superseding the estimator artifact is appended from line 332 with sections 1-19 unedited; so where frozen letter and amended code differ both are printed (section 11) and neither is corrected.
- Nothing in the pack is externally validated; the one consistency figure that matters (far-window residual reproduction to 0.06 %) is in evidence/p1_spatial_2beta_v2/VERDICT.md section 3.
