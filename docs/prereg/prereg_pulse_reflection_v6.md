# Pre-registration v6 — pulse reflection measurement architecture and capability gates

**Status: PROPOSED. FROZEN AT FILING. NOT EXECUTED. NO DATA COLLECTED UNDER THIS TEXT.**

This file is **pre-registration v6** in the pre-registration series and, for the measurement method it
governs, **measurement protocol v2**. Both names denote this one file (§1.2). Nothing written here has been
run. Every threshold Part 1 needs but does not fix is marked *"threshold to be fixed in Part 2"* and is
deliberately left blank.
§7 discharges each of these as a rule rather than as a number: every gate requires the bound to be
declared, with its coverage, before its own test runs, because fixing a number before the instrument
exists would be filing a guess as a constraint. That is deliberate, and is the only reading under
which §7 does not breach §1.

| Field | Value |
|---|---|
| Document version | Pre-registration **v6**; measurement **protocol v2** |
| Supersedes (method series) | `docs/prereg/offline_referral_protocol_v1.md` (protocol v1) |
| Succeeds (governance series) | `docs/prereg/prereg_pulse_reflection_v5.md` (pre-registration v5) |
| Class | Prospective pre-registration. Rules fixed **before** the data they govern exist. |
| Freeze | this text, as of filing. Any later change is a **v7-style file**, never an edit to this one. |
| Execution | None. No run, no solve, no analysis has been performed under this text. |
| Approval | Not requested. The file is complete as filed: §1–§6 architecture and rules, §7–§13 capability gates, acquisition, uncertainty and prohibitions. |
| Filing | `docs/prereg/prereg_pulse_reflection_v6.md` |
| Part 2 | Included in this file as §7–§13. One artefact, one freeze: Part 2 was appended before filing, so no threshold crossed a freeze boundary. |
| Authority | This file constrains what may be **claimed**. It authorises no run of anything. |

## 1. Status and scope

### 1.1 What "prospective" is doing in the title

The value of a pre-registration lies entirely in its ordering in time: the rules must exist, be fixed, and
be citable in a diffable form **before** the data they judge. Written after the data, the same sentence is
a rationalisation; written before, it is a constraint. Therefore, at the moment of filing:

1. no measurement produced under these rules exists — not a waveform, not a station trace, not a field
   record, not a derived coefficient;
2. every quantity in this document is of exactly one of three kinds: **(i)** a property of the frozen
   numerical configuration (geometry, cell size, time step, pulse frequency); **(ii)** a number already
   published in a frozen predecessor and cited here with file and line; **(iii)** a placeholder Part 2 will
   fix, written as *"threshold to be fixed in Part 2"*. There is no fourth category, and in particular no
   result obtained under this protocol;
3. the ordering claim is checkable rather than asserted: this file's filing commit precedes any commit
   introducing data it governs. A file can be edited afterwards; commit ordering cannot be forged without
   rewriting history, which is read-only to every agent bound by this document.

### 1.2 Naming: one file, two version numbers

- **pre-registration v6** — position in the governance series (v4 → v5 → v6). Use this label when the
  question is *what does the pre-registration permit, forbid or require*.
- **measurement protocol v2** — position in the method series (protocol v1 → protocol v2). Use this label
  when the question is *how is a reflection coefficient measured*.

Both labels denote this same file; they are not two documents and must not be cited as if they were. A
citation that mixes them ("prereg v2", "protocol v6") is a citation error, to be corrected rather than
interpreted. Part 2 completes the same rule set and, from filing, is §7–§13 of this same file; the split is
editorial only and carries no separate freeze.

### 1.3 Frozen predecessors — cited, never touched

| File | What it is | Standing after this filing |
|---|---|---|
| `docs/prereg/prereg_pulse_reflection_v5.md` | governance pre-registration: PML claim structure, preconditions P1–P6, gate G1 | **Frozen. Neither altered nor re-scored.** v6 does not rewrite v5's criteria; where v6 restricts more, both apply and the stricter binds. |
| `docs/prereg/offline_referral_protocol_v1.md` | protocol v1 — the measurement method retired in §2 | **Frozen. Not edited, not re-scored.** Its execution result stands exactly as recorded. |
| `docs/report/offline_referral_result_v1.md` (+ `.json`) | the executed v1 analysis and its criterion outcomes | **Frozen. Not re-scored, not re-interpreted.** Cited in §2 only for numbers it already states. |
| `evidence/phase_budget/SUMMARY.md` | phase budget: timing terms, settle/truncation costs, image bias, SNR | **Frozen. Cited, not re-derived**, except where §6 shows its arithmetic. |

No file above is modified by this filing; this document adds exactly one new file. It **re-scores
nothing**: the v1 outcomes (Failed A1/A2, Unresolved A3/A4/A5) enter §2 as *inputs*, not as conclusions of
§1. Where a number is quoted the predecessor is named; where one is derived for the first time (§6.2) the
derivation is shown, so it can be checked without trusting this text.

### 1.4 Scope: two subjects, and nothing else

1. **Measurement architecture** — the decomposition of a reflection measurement into *levels* (Level 1,
   local wave separation at one plane; Level 2, referral to a common plane), what each level takes as
   input, what each may output, and what each must refuse to output. §3–§6.
2. **Capability gates** — the
   named capabilities that must pass before a level is executable at all, and the rule that a gated level
   which has not passed is **unrunnable**, not "runnable with disclaimers". Capability definitions and
   criteria live in Part 2 §7; §5 and §6 cross-reference them by name.

Explicitly outside scope: the PML question, the termination physics, and any statement about how the line
behaves at its far end (§1.5).

### 1.5 No PML claim; no PML run authorised

There is **no claim in this file about perfectly matched layers**: not that they absorb, not that they
reflect, not that any residual attributable to them is small, not that any quantity produced by a Level 1
or Level 2 measurement is a PML property. v6 does not authorise a PML study, does not schedule one, and
creates no route by which a measurement predicated on this document becomes a PML conclusion. The PML claim
rule of v5 stands unchanged; a future PML claim must be made under v5's rule and its own separate
pre-registration. A reading of this document that yields a PML claim is a misreading and should be reported
as one rather than argued from.

### 1.6 What changed relative to protocol v1, in one paragraph

Protocol v1 measured a reflection coefficient by referring a **magnitude** between stations under an
assumed single-exponential decay with two free parameters (A0, alpha), then used that same fitted alpha to
correct the **phase** at the same stations. Its own executed result failed four of five criteria, and the
failure mode is diagnostic rather than incidental (§2.2). Protocol v2 replaces the assumed-propagation
referral with a **measured** wave separation at a plane (Level 1), makes referral a separate and gated
operation (Level 2, §5), and makes phase a measured quantity with its own gate (§6) instead of a term
borrowed from a magnitude fit. No estimator from v1 is carried forward as an assumption, and v1's records
are not used to set, tune or sanity-check any threshold here.

## 2. What was retired and why

### 2.1 Retired: 1-D two-way exponential magnitude referral, as a measurement method

The retired method: assume one forward and one backward travelling wave in one dimension; assume gamma =
alpha + j beta constant over the measured span; assume the backward-wave amplitude is A0 times the
forward-wave amplitude at a reference station; assume the observed magnitude ratio at a station a distance
d from the reference obeys

    m(x) = |A0| * exp(+2 alpha d(x))                     (v1 §3.4, magnitude form)

Fit (A0, alpha) across several stations; then use the **fitted alpha** to strip the propagation term from
the **phase** of the same ratios,

    psi(x) = wrap( arg ratio(x) + 2 beta_cw d(x) - pi )   (v1 §3.4, phase form)

and read the residual spread of psi as consistency.

That method was pre-registered as protocol v1 and executed. It is **retired as an accepted measurement
method**. "Retired" means: no future result may cite a reflection coefficient, an attenuation constant, or
a boundary coefficient produced by this method as a measurement. The method may be re-examined as a
hypothesis; it may not be used to produce a number.

| Criterion | Rule as pre-registered (v1) | Observed | Verdict |
|---|---|---|---|
| **A1** | reduced chi-square of the magnitude referral fit, chi2/dof <= 3 | chi2 = 6.62634 at dof = 1, i.e. 6.62634 | **FAIL**, 2.21x the limit |
| **A2** | abs(A0 - 1) <= 2 * SE(A0) | abs(A0 - 1) = 13.4925 vs 5.245455 = 2 x 2.62273 | **FAIL**, 2.57x the limit |
| **A3** | dof >= 2, so that a residual is informative | dof = 1 (two fitted parameters, four stations) | **FAIL** by construction |
| **A4** | abs(wrap(phi_i - phi_j)) <= sqrt(T_beta,ij^2 + (omega dt_pair)^2) | never evaluable: the sub-step picker its dt_pair presupposes did not exist (protocol v1:145, "picker NOT BUILT") | **Unresolved a priori** — re-read in §6.5 as *not evaluated* |
| **A5** | two independent stations must agree on local abs(ratio) to within a resolution floor | cell 18: abs(ratio)(O1) = 1.3102184 vs (O2) = 1.1206251, difference 0.189593 vs 0.002017 | **FAIL**, 94.0x; cell 18 excluded from the fit |

The four-station variant reports A0 = 0.0060852 +/- 0.00046198, alpha-hat = 23.835188 +/- 0.338972 m^-1,
dof = 2, chi2/dof = 1123.4582. **Both fits fail A1 and A2**, so no configuration of the method passes. The
v1 label state is *Failed* (A1, A2) with *Unresolved* (A3 dof 1; A4 a priori; A5 station exclusion), with
the consequence that **no alpha bound and no |Gamma_src| bound is quotable**. v1's bottom line (§(g)) reads
"UNDECIDED at best — and informatively Failed".

Provenance: commit `94753f2`; `evidence/referral_diagnostic/SUMMARY.md` and
`.../offline_referral_result_v1.json`; criterion rules from protocol v1.

### 2.2 Why the failure is about the model, not the code

The estimator was exercised on synthetic data with known (A0, alpha) and recovered both within the reported
uncertainties; on synthetic input it passes the same criteria it fails on the v1 records. The defect
therefore lies in the pairing of **model to records**: the measured magnitudes are not consistent with a
single-exponential, single-mode, two-parameter referral at the accuracy the criteria demand.

Two readings survive and this document does not choose between them: either the records contain something
the model does not represent (a second mode, a standing structure, a source or receiver artefact, or a
boundary whose reflection is not the modelled one), or the sampled span does not admit a constant-gamma 1-D
description at that accuracy. Each reading forbids the method; **neither is a statement about the
boundary.**

This is why the method is retired rather than re-tuned. Re-tuning would be a search for parameters that
make the same records look acceptable — precisely the post-hoc move §1.1 exists to prevent, and one the two
contradicting fits of §2.1 have already shown to be unconstrained (alpha-hat recovered with opposite signs,
-16.015911 and +23.835188 m^-1).

### 2.3 Not retired: propagation-based referral as physics

The **physics** is not retired. That a wave on a uniform line accumulates phase at beta and decays at
alpha, and that a coefficient at a remote plane can in principle be recovered from a local measurement plus
a propagation correction, is not in question. What the v1 execution establishes is narrower and must be
quoted no more widely than this:

> These records, under this estimator, do not support the 1-D exponential referral model at the accuracy
> the criteria demand.

That sentence is the whole content of the diagnostic. Anything stronger — that referral is impossible, that
attenuation is not exponential, that the boundary is reflective, that it is not reflective — is unsupported
and must not be written, here or downstream.

### 2.4 Hard prohibitions carried forward

- **P-1** No value or bound of **alpha** may be quoted from v1's records — not a point estimate, not an
  interval, not an upper limit, not even a sign.
- **P-2** No value or bound of **Gamma_src** (source or boundary coefficient) may be quoted from v1's
  records.
- **P-3** No **PML conclusion** of any kind may be drawn from v1's records (§1.5 applied to the material
  most likely to be misread).
- **P-4** v1's records may **not** be used to tune, select, weight, calibrate or sanity-check any
  threshold, tolerance, gate or estimator in v6. No v6 threshold may be chosen as "the value v1 would have
  passed"; if a v6 threshold happens to sit near a v1 figure, the coincidence is not evidence and must
  never be presented as agreement.
- **P-5** Exactly one v1-derived number is quotable: `alpha_hat = -16.015911 +/- 0.907628 m^-1` (chi2
  6.626339), and it is quotable **only as information, and only immediately adjacent to the word
  "unvalidated"** — e.g. "alpha_hat = -16.015911 +/- 0.907628 m^-1 (unvalidated)". Never in a table cell
  without that word in the same cell, never in an abstract, never as a comparison target, never as an
  input. Rationale: it is a fitted parameter of a model that failed its own criteria, and the companion fit
  returns the opposite sign with comparable confidence — the contradiction is itself the clearest
  demonstration that neither number means anything.
- **P-6** No v1 output may be presented as an achievement, a near-miss, or a baseline that v2 improves
  upon. v1 failed; v2 starts from capabilities, not from a score to beat.

### 2.5 What survives

Kept, because it is equipment rather than conclusion: the **station** concept and recorded geometry (§3);
the frozen configuration as the only admissible source of Z0 candidates (§4.4); the habit of **grading a
method before using it**; and the phase budget (§6), an account of what timing accuracy costs that depends
on no failed fit. Dropped: the estimator, the free parameters (A0, alpha), the single-step structure in
which referral and coefficient estimation were one act, and the assumption that a magnitude fit can licence
a phase correction (§5.4).

## 3. Definitions and reference planes

### 3.1 station, and station plane x_s

A **station** is a location in the computational domain at which the field solution is sampled so as to
yield, for the same time samples, a voltage V and a current I on the line cross-section. A station is an
instrument placement, not a physical object: two stations at different planes are two measurements, and the
distance between them is a property of the placement, not of the line.

Each station has a **station measurement plane x_s**, the plane on which its (V, I) pair is defined.
Positions are recorded in cell index (primary key) and metres (CELL = 2.6666666666666667e-4 m); frozen
references are IX_PORT 7, PEC_FACE_CELL 440, PML_FACE_CELL 434. **Same-plane rule:** V and I are sampled on
the same plane; a V from one plane with an I from another is not a station and yields no coefficient (§4.5,
C-4).

### 3.2 The common reference plane x_0

A single plane, chosen once per study and recorded in that study's configuration **before any data are
taken**, to which local coefficients are referred (if and only if Level 2 is available, §5) so that results
from different stations become comparable. x_0 is a *reporting* convention: it moves no boundary and
changes no physics, it fixes the plane at which a number is quoted. Every reported coefficient names its
plane.

### 3.3 a+, a-, Gamma_loc(x_s), Gamma(x_0)

**a+ , a-** — forward- and backward-travelling wave amplitudes at a plane, in the normalisation §4.2 fixes.
They are the **output of a wave separation**, not primitives: neither is measured directly, both are
constructed from (V, I, Z0). Quoting a+ or a- without the normalisation and the Z0 quotes a construction,
not a measurement.

**Gamma_loc(x_s) = a-(x_s)/a+(x_s)** — the local reflection coefficient at the station plane:
dimensionless, complex, frequency-dependent, and meaningless without its plane.

**Gamma(x_0)** — the reflection coefficient referred to the common reference plane. Referring requires a
qualified propagation constant (§5) and is forbidden until the gate of §5.3 passes.

### 3.4 The standing rule on planes

> **A local reflection measurement is not the reflection coefficient of a remote boundary, and must never
> be reported as one.**

Gamma_loc(x_s) contains the accumulated effect of everything between the plane and whatever actually
reflects: decay, dispersion, any second mode, any standing interference. Attributing it to a distant
feature silently performs the referral §5 gates and, when that feature is a numerical absorber, is exactly
how a PML acquires a fabricated reflectance. Reporting Gamma_loc as "the" coefficient of the termination is
a category error before it is a numerical one.

Corollary — reporting Gamma(x_0) at all requires one of: **(a) a defensible de-embedding procedure** — an
explicit inverse operation, independently justified, separately validated, with its residual error
quantified; or **(b) a plane close enough to the boundary** that the residual referral correction is
smaller than the uncertainty it would remove, with that residual quoted. **Which of (a) or (b) was used
must always be stated** in any report of Gamma(x_0) or of an intrinsic coefficient; a report naming neither
is non-compliant regardless of its numbers. Where the plane is not close and no de-embedding is qualified,
the only admissible output is Gamma_loc at a named plane (§4.6).

### 3.5 Words that may not be used loosely

Each of these asserts by itself that the §5 gate has passed; using the word without the gate is a claim,
not shorthand: "reflection coefficient" without a named plane (non-compliant — use Gamma_loc(x_s));
"intrinsic" as a synonym for "corrected"; "absorbed", "matched", "terminated" of anything derived from a
*local* measurement; "referred" of a number corrected by an unvalidated propagation model.

## 4. Level 1 — local wave separation at one plane

### 4.1 Definition

Level 1 takes V(t) and I(t) sampled synchronously at one plane, plus a modal impedance Z0 attributed to
that cross-section, and returns (a+, a-) and hence Gamma_loc(omega). Nothing else is used and nothing
further is inferred.

### 4.2 The separation, the normalisation choice, and its consequences

Chosen form (voltage/current normalised):

    a+ = (V + Z0 I) / 2          a- = (V - Z0 I) / 2

Power-normalised alternative, noted but **not** chosen:

    a+ = (V + Z0 I) / (2 sqrt(Z0))    a- = (V - Z0 I) / (2 sqrt(Z0))

**Rule: pick one normalisation and require consistency everywhere.** v2 chooses the first. Consequences are
to be respected, not re-derived: (1) **Gamma = a-/a+ is invariant** under the choice, the sqrt(Z0)
cancelling — a reported Gamma that depends on which normalisation the code used is a bug, never a property
of the line; (2) **|a+|^2, power and anything from squared amplitudes are not invariant** — they are
computed in the declared normalisation, or converted first, with the factor 1/(2 Z0) written explicitly in
the code at the point of crossing; (3) mixing the two inside one calculation is prohibited.

### 4.3 What Level 1 requires, and what it does not

**L1-A (sufficiency).** Level 1 is executable given (i) V at a plane, (ii) I at the *same* plane at the
same time instants, (iii) a modal impedance Z0 attributed to that cross-section.

**L1-B (non-requirement).** Level 1 does **not** require the propagation constant, does not require beta,
does not require alpha, and does not require any referral distance. It contains no model of the line
between planes because it involves only one plane.

**L1-C (the v1 degeneracy is absent by construction).** Alpha never appears in Level 1, so the alpha/A0
degeneracy that left protocol v1's fit unconstrained (two free parameters against one degree of freedom,
§2.1 A3) **cannot occur** — not because fitting improved but because the quantity has no route into the
calculation. This is the structural reason for adopting Level 1; it is **not** an accuracy improvement over
v1 and must not be described as one.

**L1-D (falsifiability).** With Z0 fixed externally, Level 1 has no free parameters and its output cannot
be tuned toward acceptability. If Z0 is treated as free the degeneracy returns immediately (Gamma depends
on Z0) — hence §4.4: Z0 is *named and characterised*, its sensitivity *reported*, never fitted away.

**L1-E (limits).** Level 1 says nothing about anything outside its plane: not the line upstream, not the
boundary downstream, not the attenuation between planes. Any sentence extending it is governed by §3.4 and
§5.

### 4.4 Z0 must be named, characterised, never conflated

This is the most likely place for v2 to repeat v1's error in a new costume. Three distinct impedances exist
and they are not interchangeable:

| Designation | Value and provenance | What it is | Admissible for |
|---|---|---|---|
| **quasistatic microstrip** | Z0 = 48.0237405 ohm, `evidence/termination/NOTE.md:35`, DR-37 w = 3.2 mm quasistatic ladder (anchor 0.3423544 = 50/(2 Z0 + 50)) | a quasistatic 2-D result for one specific strip width; a **design target** | quoting as a reference value; **not** substituting for the modal impedance of another discretisation without a written argument |
| **modal / power-current impedance of the FDTD cross-section actually run** | computed for NX/NY/NZ 440/60/33, N_STRIP 12, N_SUB 6, N_PML 6, CELL 2.6666666666666667e-4 m; definition-dependent | the cross-section's impedance under the discretisation that produced the records | the **only** admissible Z0 in §4.2 for records from that configuration |
| **earlier ladder runs and retracted twins** | e.g. the twin anchor 0.34465 | superseded or retracted as non-independent | **never** (§2.4 P-6); the twin value may not be used even as a cross-check |

The modal impedance is definition-dependent, so the definition is named: **Z_PV = V^2/(2P)**, **Z_PI =
2P/I^2**, **Z_VI = V/I** (the ratio actually appearing in §4.2). The three differ; only one belongs in a
given formula.

- **Z0-1** Every reported Gamma_loc names the Z0 used: value, definition (Z_PV / Z_PI / Z_VI), provenance.
- **Z0-2** The **sensitivity band dGamma/dZ0 is reported**, obtained by varying Z0 over its own stated
  uncertainty and — separately — over the spread between definitions where the choice is contested. A
  reporting requirement, not optional hardening.
- **Z0-3** Z0 is either fixed externally or estimated, never both at once; if estimated, the estimation is
  a separate step whose output and uncertainty are recorded **before** any Gamma is computed, and L1-D
  applies in full.
- **Z0-4** A quasistatic ladder value for a different strip width is a different quantity; substituting it
  requires an explicit written argument and a flag wherever the number appears. **Z0 may never be obtained
  by fitting the very records it will separate** — that reintroduces the v1 circularity through the side
  door (§5.4).

### 4.5 Convention requirements (all mandatory, all recorded)

- **C-1 Sign of I.** I is positive in the +x direction, the direction of propagation of a+. Inverting it
  exchanges a+ and a- and turns Gamma into 1/Gamma; symptoms are abs(Gamma) >> 1 or a suspiciously
  reciprocal result. The convention lives in the code and in the report.
- **C-2 V as a line integral of E across the gap** (strip to ground on the station's cross-section),
  integration path stated. A voltage assembled from a point sample of E is not a voltage for this purpose.
- **C-3 I as a closed H-contour integral** around the strip (Ampere), contour stated, radius/offset
  recorded: the contour geometry affects the result and belongs in the metadata.
- **C-4 Same plane, same time samples.** V and I both on x_s (§3.1) at the same index n. If the
  implementation's V and I are staggered by half a cell (Yee), the stagger is undone by an explicit
  documented operation whose error is characterised — not ignored, never absorbed into Z0. No interpolation
  between time levels unless declared, and any such interpolation becomes a term in the uncertainty.
- **C-5 a± normalisation declared** (§4.2) and consistent with every power or energy statement in the same
  report.
- **C-6 Frequency handling declared** — whether Gamma_loc(omega) comes from a Fourier transform of the (a+,
  a-) time series or from a single-frequency phasor at the operating frequency, because the two carry
  different bias structures (§6.6, Route B).

### 4.6 Output of Level 1 — exact specification

A Level 1 result consists of, and only of: (1) **Gamma_loc(omega)**, complex, at a **named station plane
x_s** (cell index and metres), at the frequencies computed; (2) a **complex uncertainty** (real and
imaginary, or magnitude and phase) with the method of estimation stated, errors correlated between stations
reported as a covariance rather than as independent bars; (3) the **Z0 sensitivity band** (§4.4, Z0-2)
quoted alongside and never merged into (2) — one is parameter ignorance, the other estimator variance; (4)
the **convention block** of §4.5, inline or by a recorded configuration hash; (5) an explicit statement
that (1)–(4) are **local** — no referral (§5), no attribution to a boundary (§3.4). A Level 1 result
omitting (3) or (4) is not a Level 1 result and may not be cited as one.

## 5. Level 2 — referral to a common plane

### 5.1 The operation and its sign convention

Given Gamma_loc(x_s) and a **qualified** gamma = alpha + j beta:

    Gamma(x_0) = Gamma(x_s) * exp( -2 gamma (x_s - x_0) )     (de-referral, x_s -> x_0)
    Gamma(x_s) = Gamma(x_0) * exp( +2 gamma (x_s - x_0) )     (forward referral, x_0 -> x_s)

Sign convention, written out and mandatory in code and report: **(1)** time convention exp(+j omega t),
declared once, everything else following from it; **(2)** +x is the direction of propagation of a+ — the
same +x that fixes the sign of I (C-1); **(3)** gamma = alpha + j beta with **alpha > 0 for a decaying
wave** as used in exp(-gamma x) — note v1's fitted alpha-hat carries the opposite sign in its own
parametrisation (§2.4 P-5), so the two conventions are not interchangeable and no v1 alpha may be
transplanted into these formulas; **(4)** with x_s downstream of x_0 and alpha > 0, de-referral *reduces*
the magnitude (the backward wave is attenuated on its way back) and rotates the phase by -2 beta (x_s -
x_0), both applied by the same complex factor; **(5)** d = x_s - x_0 is signed, and whether x_s lies
upstream or downstream of x_0 is stated along with the reason for placing x_0 where it is; **(6)**
magnitude and phase de-referral use the same complex gamma in one operation — a magnitude correction with
one alpha and a phase correction with a different beta is prohibited (§5.4).

Sign note relative to protocol v1 §3.4, which wrote `+ 2 beta_cw d(x)`: v1's `d(x)` is measured from the
far station toward the near one, so v1's phase form carries the opposite orientation. The two agree once d
is defined; a referral written without an explicit orientation of d is ambiguous and inadmissible.

### 5.2 HARD GATE — Level 2 is forbidden until gamma qualification passes

> **GATE G-gamma. No referral may be performed, reported, plotted, tabled, or used as an intermediate in
> any other calculation until the capability identified as `C6` in Part 2 §7 ("gamma qualification") has
> passed its own criteria.**

Capability identifiers are fixed in Part 2 §7; `C6` is the identifier in force as Part 1 was drafted. If
Part 2 renumbers, the cross-reference is corrected by a v7-style file, never silently reinterpreted.

What the gate requires, as Part 1 understands it (the criteria live in Part 2): that the gamma used to
de-refer is a property of **the line under the same discretisation, the same cross-section and the same
frequency band** as the measurement; is established **independently of the measurement it is later applied
to**; and carries an uncertainty small compared with the effect being corrected. Consequences:

- The gate is not "gamma is available" but "gamma is **qualified**". A gamma taken from theory, from a
  different strip width, from a different N_SUB, or from a fit to the very records it will correct, does
  not pass.
- The pass is **scoped** — per configuration, per cross-section, per band — not global. A pass at one
  operating point licenses nothing elsewhere.
- Until it passes, the only admissible output is Gamma_loc at a named plane (§4.6), and the phrase
  "referred to x_0" may not appear in any result from this project.
- Failure of the gate is **not** a licence to proceed with a nominal gamma plus a caveat. A gated level
  that has not passed is **unrunnable**, not runnable-with-disclaimers (v5's precondition rule — if
  violated, STOP — applied to a capability rather than an input).
- When it passes, referral becomes an ordinary operation whose own residual uncertainty is a reported term
  in the error budget. It is never called negligible: "negligible" is a claim needing the number that makes
  it true.

### 5.3 The v1 error this gate prevents

Protocol v1 used an alpha obtained by fitting a **magnitude** referral to justify a **phase** referral of
the same records. That is circular in a way the algebra hides: the validity of the phase referral is part
of what the magnitude fit was supposed to demonstrate, and the fit's parameters were free to absorb the
very discrepancy that would have exposed it. The estimator could always find (A0, alpha) making the
magnitudes "consistent", and that same pair then fixed the phase correction, so no data could ever have
refuted the referral. Unfalsifiable by construction — which is why v1's A3 (dof) matters more than its
chi-square.

Under v2 the loop is broken structurally: gamma is not fitted to the records it corrects (G-gamma); Level 1
needs no gamma at all (L1-B), so the quantity that was free in v1 is not a Level 1 input; magnitude and
phase corrections, if applied, are one complex operation with one qualified gamma (§5.1, item 6) and cannot
drift apart; and if the gate does not pass there is no referral, hence no circular one. This is what
"prohibited by construction" means here — not a rule agents promise to observe but an architecture in which
the offending quantity has no route into the calculation. L1-C makes the same move for the alpha/A0
degeneracy.

### 5.4 Output of Level 2 — and its limit

**Gamma(x_0)**, complex, at a **named** x_0, together with: (i) the qualified gamma, its provenance and
scoped pass reference; (ii) the referral distance and its orientation (§5.1, item 5); (iii) a complex
uncertainty that **includes the referral term**; (iv) the Z0 band from Level 1 propagated, not discarded;
(v) the §3.4 statement of which of (a) de-embedding or (b) close-plane was used.

Still not included, and never to be implied: the reflection coefficient of a boundary when x_0 is not at or
near it. **§3.4's standing rule survives Level 2 unchanged.** Level 2 is a change of plane, not a licence
to name a boundary, and "the reflection coefficient of the termination" stays unavailable at any plane that
has not satisfied §3.4 (a) or (b).

## 6. Phase measurement and the phase gate

### 6.1 Why phase needs its own section

Phase is the binding constraint, not magnitude. A magnitude can be averaged over a long record; a phase
trusted to a degree needs a time reference good to 0.48 ps at f = 5.83 GHz, about one time step (dt =
0.508420 ps). No part of v1's architecture *measured* phase: it computed a phase correction from a fitted
beta. Protocol v2 measures phase, or it does not have one.

### 6.2 The derived phase table

Conversions, stated once, from the frozen configuration (f_pulse = 5.83 GHz, DT_FROZEN =
5.084199652082656e-13 s = 0.508420 ps):

    1 degree of phase   = 1 / (360 * f_pulse) = 0.476463 ps
    phase per time step = 360 * f_pulse * dt  = 1.067072 degrees
    steps for a tolerance T = T / 1.067072        ps for a tolerance T = steps * 0.508420

| Pair (GHz) | Nominal relative phase (deg) | T_beta,ij (deg) | deg per step | T_beta (ps) | T_beta (steps) | v1 status |
|---|---|---|---|---|---|---|
| 60–120 | 225.632 | 1.703 | 1.067072 | 0.8114 | 1.5960 | primary |
| 120–200 | 300.843 | 2.271 | 1.067072 | 1.0820 | 2.1283 | primary |
| 18–60 | 157.943 | 1.192 | 1.067072 | 0.5679 | 1.1171 | not evaluated (v1 made it conditional on A5) |

**What T_beta,ij is:** the phase tolerance attributable to beta itself for pair (i, j) — the phase error
that the uncertainty in beta produces across that pair's separation. A property of the propagation model,
not of any estimator, and the number a timing method must beat. **Provenance:** T_beta and nominal phases
from protocol v1 §3.6 and `evidence/phase_budget/SUMMARY.md` §1–§2; steps and ps derived here from the
conversions above, matching SUMMARY.md's worked arithmetic. The nominal-phase column is **quoted, not
derived**.

**One tolerance in three costumes.** SUMMARY.md §2 tabulates the 60–120 pair three ways: 0.7980 steps
(0.4057 ps, 0.8515 deg) as a standard uncertainty; 1.5960 steps (0.8114 ps, 1.703 deg) as the peak-to-peak
requirement adopted; 3.1919 steps as a four-sigma span. One physical tolerance quoted three ways — three
conventions, not three results — which is why §6.3 refuses an unlabelled Δt.

### 6.3 Δt is peak-to-peak unless explicitly labelled otherwise

> **Delta-t (Δt) denotes a PEAK-TO-PEAK arrival-time difference unless it is explicitly labelled with
> another convention at the point of use.**

Rationale: the quantity entering the gate is the largest phase error a timing method can hand to the
referral — the *spread* of the arrival-time estimate, not its standard error. Protocol v1 already used
peak-to-peak (v1:341, v1:344–348); v2 keeps that convention for continuity and because it is the
conservative reading. Other conventions are permitted but **must be labelled where used**, and the three
are **not interchangeable**:

- **peak-to-peak** (default) — the full spread;
- **max-permitted** — a *requirement* on the picker (a design limit), not a measurement of it;
- **standard uncertainty** — an estimator's sigma; substituting it into a gate written for peak-to-peak
  silently loosens the gate by the ratio between them (two to four, per the three-costume arithmetic
  above), which is exactly the quiet relaxation this document exists to prevent.

**Rules.** A Δt without a convention label is non-compliant and may not be used in a gate. A comparison
between a peak-to-peak *requirement* and a standard-uncertainty *performance* is invalid and must not be
reported as a pass or a failure — a category error before it is a number.

### 6.4 The gate rule

> **GATE G-phi. If omega * Δt_pair exceeds T_beta,ij for a pair, then a timing-based phase method is
> INCAPABLE at that pair's required accuracy.**

A failure of G-phi is a statement about the **measurement method**, not about the physics. It does not say
that referral is wrong, that the line does not propagate, that the boundary reflects or does not, or that
any coefficient has any value. It says: with this clock, this record length and this arrival-time
estimator, the phase cannot be pinned to T_beta, therefore **no phase referral at that pair may be
reported**. The admissible responses are to change the method (§6.6) or to declare the pair out of scope —
never to widen T_beta, never to re-read the failure as a physical effect.

This is the distinction protocol v1's A4 obscured. A4 was written as a consistency criterion on the
*physics*, with a timing term folded into the tolerance: PASS iff abs(wrap(phi_i - phi_j)) <=
sqrt(T_beta,ij^2 + (omega dt_pair)^2). At the 60–120 pair, with v1's own 8.5366 deg timing term, that
combined tolerance is 8.705 deg — **five times T_beta**. G-phi permits no such thing: the timing method
itself must deliver 1.5960 steps peak-to-peak *before its phase may be used at all*. The tightening is
deliberate, and it is why a v1-style A4 could have passed while the phase referral remained worthless.

### 6.5 v1's A4, reclassified

- **Never evaluable.** A4 presupposes a sub-step arrival-time picker that did not exist at filing: protocol
  v1:145 records "picker NOT BUILT". A4's own input was absent, and the v1 result correctly labels it
  unresolved *a priori*.
- **Reclassified as an instrument limitation.** Under G-phi, A4's status is **incapable at the required
  accuracy at filing time**. Its "Unresolved" label is to be read as *not evaluated*; it is evidence for
  nothing — not for referral, not against it, and certainly not for any property of the boundary.
- **Not carried into v2 as a physics criterion.** Its role is taken by two gates: G-phi on the method
  (§6.4) and G-gamma on the referral (§5.2). "Is the phase consistent with referral?" becomes answerable
  only after both pass, and it is a different question from either.
- **No licence.** Nothing about A4's status licenses any claim about the boundary, the PML, alpha or Gamma.
  §2.4 applies verbatim.

### 6.6 Candidate routes to the phase gate

Three routes are recorded. **No route is mandatory and none is pre-approved.** Selection is by §6.7; each
route's own validation is §6.8.

**ROUTE A — sub-step pulse-peak arrival picking.** *Mechanism:* locate incident and reflected pulse peaks
with a sub-step interpolator; phase difference from dphase = omega * dT, dT the peak-to-peak arrival-time
difference. *Requirement:* Δt = **1.5960 steps peak-to-peak** for 60–120, the strictest applicable pair
(120–200 needs 2.1283; 18–60's 1.1171 is not evaluated). *Status:* the picker does not exist — protocol
v1:145 records "picker NOT BUILT"; this is the route v1 presupposed and never built, and v2 records it as
unbuilt. *Risk:* a peak is not a delay in the sense phase cares about — peak position depends on pulse
shape, dispersion and taper, and its bias is not the interpolation resolution (§6.8). The very fine
interpolation Route A invites is the failure mode §6.8 names.

**ROUTE B — complex frequency-domain phasor at the operating frequency.** *Mechanism:* transform both
records, take the complex amplitude at the operating frequency (or across a narrow band), form the complex
ratio; phase from its argument. No arrival time is extracted. *Key consequence:* in a **single-clock run
the relative timing term is identically zero** — both records share one time base, so no common time offset
can enter the ratio's phase. v1's 8.5366 deg per eight steps is a statement about *arrival-time picking*
and therefore does **not** bound Route B; it bounds Route A only, and carrying it into a phasor discussion
is an error of subject. *Limiting terms that do apply:*

- **Settle / truncation.** The absorber must decay below the allowance before truncation. Costs in steps
  (SUMMARY.md §4): 60 GHz, gain 0.5127, 6.89 round trips, 10 525 steps, allowed residual tan(T_beta) 2.97%;
  120 GHz, 0.6839, 12.12 round trips, 18 506 steps, 3.97%; 200 GHz, 0.6902, 12.42 round trips, 18 964
  steps, 2.08%; 18 GHz, gain 1.2104, **no decay**. Against the 3200-step record in use these are **3.3x to
  5.9x too long**: Route B needs a longer record (or a different, argued truncation) before it can pass,
  and cannot serve 18 GHz under this account at all.
- **Real-tone image bias.** A single-frequency assertion on a finite window carries an image term. For N =
  547 samples = 1.6214 cycles with the image 23.37 dB down (abs(D)/N = 0.06781), the phase bias is **up to
  3.8879 deg** (mean 2.4747 deg) — 2.3x T_beta = 1.703 deg. A **mandatory correction, not a floor**: it
  must be removed by an explicit window/estimate correction whose residual is then quoted, and may not be
  absorbed by widening the tolerance.
- **SNR.** The phase error implied by the records' SNR must be computed and shown against T_beta. Quoted
  operating points carry linear SNR 33.6 / 25.2 / 48.1 (30.5 / 28.0 / 33.6 dB); whether the lowest leaves
  room under 1.703 deg is a calculation, not an assumption, and **no claim is made here that it does**.

*Status:* not implemented as a qualifying route; the settle and image terms above are why it is not a
trivial option.

**ROUTE C — complex-amplitude template fit (matched filter) against the incident arrival.** *Mechanism:*
fit the reflected record as a scaled, delayed copy of the incident record from the **same run** (or of a
template built from it) in the complex domain; the scale factor is the complex ratio, the delay a fitted
parameter with a fitted uncertainty, the residual a goodness of fit — phase, delay and error bar from one
fit. *Attractive properties:* one fit yields the phase plus an independently interpretable delay whose
mutual consistency is an internal check; working against the incident arrival in the same run cancels
common-mode clock and drift by construction, as in Route B; no long single-tone window is needed, so Route
B's real-tone image bias is not the binding term; the uncertainty is a fitted quantity rather than an
interpolation resolution. *Status:* **PROPOSED BY THE IMPLEMENTER. NOT YET REVIEWED by the theory
engineer.** This marking must appear wherever Route C is mentioned in any report derived from this
document. It is included because §6.7's rule must be allowed to choose it, not because it is endorsed.

### 6.7 Selection rule

**The route is whichever is simplest while meeting the strictest applicable per-pair requirement**, where
"meets" means passes §6.8's validation and "simplest" means *least machinery that must be separately
validated* — a route with two unvalidated components is not simpler than a route with one, however short
its description. No route is mandatory, none pre-approved, none excluded by seniority or lineage. **Loyalty
to an estimator is not a criterion:** if a route fails it is replaced, and the milestone is **phase
accuracy**, not the survival of any particular method — a document that defends a method after it has
failed the gate has confused the instrument with the measurement. Route selection happens **before** data
are taken (the point of this filing) and the chosen route's requirement set is recorded at that moment;
switching routes after seeing data requires a v7-style file and must state what was seen. Several routes
may be exercised on synthetic validation data; only one may be declared the measurement route for a given
real run.

### 6.8 What "passes" means for any route

Every route is validated on **synthetic fractional-delay signals** before it touches a real record. The
synthetic set must include a realistic noise level (at the SNR the real records will have), the realistic
pulse shape and its taper, a delay applied as a **fractional** shift so the truth does not sit on the
sampling grid, and a range of delays spanning at least the tolerance being claimed. Required reporting,
separately and never as one number:

1. **BIAS** — mean error against the known fractional delay, as a *curve over delay*, not a scalar, because
   peak-picking bias is delay-dependent and periodic in the fractional part;
2. **UNCERTAINTY** — the spread, with the method of estimation stated;
3. **the combined statement** — bias plus the appropriate multiple of uncertainty, in steps and in degrees,
   against that pair's requirement.

**Prohibited as evidence of passing:** quoting the interpolation resolution, a timestamp precision, the
grid spacing, or "sub-step" as an achievement. **A finely interpolated timestamp without a bias
characterisation has not passed anything** — a biased estimator can be arbitrarily finely interpolated and
arbitrarily wrong. A route reporting only uncertainty, or only bias, has not been validated. Validation is
**per pair** (1.5960 / 2.1283 / 1.1171 steps) and per operating point; a pass at 120–200 carries nothing to
60–120. The validated route's bias and uncertainty then enter the referral error budget as terms, not as
assurances.

### 6.9 Note on sources

- **T_beta and nominal phases** (1.703 / 2.271 / 1.192 deg; 225.632 / 300.843 / 157.943 deg) are quoted
  from protocol v1 §3.6, against which v1's criteria were written; they also appear in
  `evidence/phase_budget/SUMMARY.md`. Where the two differ in presentation, v1 governs here.
- **Steps/ps conversions and the three-convention arithmetic** (0.7980 / 1.5960 / 3.1919 steps; 0.4057 /
  0.8114 ps; 0.8515 / 1.703 deg) are SUMMARY.md §1–§3. They are re-derived in §6.2 only to show the
  arithmetic, which reproduces the quoted values at the quoted precision.
- **Rounding artefact.** Using the rounded 1 deg = 0.476463 ps gives 1.06719 deg per step rather than the
  tabulated 1.067072. The tabulated value is the internally consistent one (360 x 5.83 GHz x 0.508420 ps)
  and is adopted; the difference is 1.1e-4 relative and moves no step count at the quoted precision.
- **18–60 has never been evaluated.** SUMMARY.md §4's settle analysis covers the 60, 120 and 200 GHz
  operating points and records at 18 GHz only gain 1.2104 with no decay. The 18–60 row is carried solely
  because protocol v1 listed the pair; its 1.1171 steps is not a measured requirement and the pair cannot
  be treated like the others.
- **The 8.5366 deg figure** is v1's timing term for arrival-time picking (eight steps at 1.067072
  deg/step). It is **not a bound** on Route B, whose relative timing term vanishes by construction (§6.6);
  it appears here only to explain A4 and to show why G-phi is stricter.
- **Image-bias figures** (N = 547 samples = 1.6214 cycles, abs(D)/N = 0.06781 = -23.37 dB, bias up to
  3.8879 deg, mean 2.4747 deg) are SUMMARY.md §4; the ratio 3.8879 / 1.703 = 2.28 is computed here.
- **Rule for discrepancies.** Where this Part 1 disagrees with a frozen predecessor about a number, the
  predecessor governs and this file is wrong: report the disagreement rather than reconcile it in prose. No
  such disagreement was found in drafting, but the rule is recorded because a discrepancy found later must
  have a defined resolution.
- **Unverified in Part 1.** SUMMARY.md §5 ("Probe count and the role of the modal impedance") bears on §4.4
  and is **not** relied on here; it is left to Part 2's capability criteria, which must cite it directly if
  they use it.


## 7. Capability gates

A capability gate admits an instrument to use; it does not produce a result. Each gate below is written as
four fixed lines: the requirement, one observable acceptance test with a stated pass condition, what
passing licenses, and what passing does not license. Every tolerance used here is already fixed in Part 1 —
§6.2 for phase, §6.3 for the peak-to-peak convention, §6.4 for the gate rule, §4.4 for impedance — and no
gate introduces a number that Part 1 does not already carry. Where a gate cannot state a tolerance out of
Part 1 it states its pass condition qualitatively and names the owning section.

### C1 — Synchronised V and I at one station plane

**Requirement.** Every station plane presents V(t) and I(t) — or E and H — from the same run, on the same
step grid, with the same time origin. A plane carrying one field or one probe is not a station (Part 1
§3.1) and may not be used to form Gamma.

**Acceptance test.** Sample a closed-form single travelling wave at one plane with both probes on identical
step grids and form the ratio V/I. Pass condition: the complex ratio returns the section impedance of the
very cross-section the probes sampled — quasistatic 48.0237405 ohm for the line of record (Part 1 §4.4) —
inside a complex bound declared before the test runs, the bound carried as a bar and not as a point.

**Passing licenses.** Formation of Gamma = (V − Z0 I)/(V + Z0 I) at that plane, and therefore every Level 1
statement in Part 1 §4.

**Passing does NOT license.** Treating probes at different planes as co-located, treating probes built on
different stencil widths as sampled at one instant, or assuming a time origin the run never recorded. And
the point that costs v1 the entire measurement: Gamma is a two-probe construct, so absent C1 there is no
Gamma at all — not a coarse Gamma, none.

### C2 — Modal impedance: definition, cross-section, and sensitivity

**Requirement.** The impedance used to form Gamma must come from the SAME cross-section the probes sampled,
and its definition must be named — power-current, power-voltage or quasistatic. Two definitions on one
cross-section give two numbers and therefore two different Gammas.

**Acceptance test.** Compute |Gamma| twice from one record, once per candidate impedance, and report the
pair together with the induced shift in |Gamma| taken from the Part 1 §4 sensitivity expression evaluated
at the reported Z0, the shift carried as a complex bar. Pass condition: both numbers and the shift are
printed. A single |Gamma| with no definition named fails by construction, whatever its value.

**Passing licenses.** Quoting |Gamma| as an impedance-conditional quantity with a named definition, a named
cross-section, and a stated sensitivity.

**Passing does NOT license.** Quoting |Gamma| without the definition; comparing |Gamma| across records that
used different definitions; or absorbing the definition spread into a fit residual and calling it noise.

### C3 — Local wave separation against a KNOWN synthetic Gamma

**Requirement.** Local wave separation must be demonstrated against a known synthetic Gamma before any
record is analysed. This is the gate v1 never passed, and it is the cheapest gate in the document.

**Acceptance test.** Three synthetic cases, each with closed-form incident and reflected templates laid on
the same step grid: (i) pure forward, Gamma = 0; (ii) pure standing, |Gamma| = 1 at a known phase; (iii) an
intermediate |Gamma| at a known phase. Pass condition: recovered magnitude and phase land inside bounds
declared before the test, and the three recoveries are reported separately — a pooled statistic hides
exactly the case that fails.

**Passing licenses.** Reading forward and reflected amplitudes separately at a plane that satisfies C1, and
reporting Gamma_loc(x_s) from a record.

**Passing does NOT license.** Inferring that separation will work on a record whose incident waveform was
never recorded (§8), or on a record where one of the two waves is so small that both probes are
forward-wave dominated — separation being possible is not separation being conditioned.

### C4 — Phase precision, bias and uncertainty reported apart

**Requirement.** Phase accuracy must be demonstrated on synthetic fractional-delay records before any
record phase is quoted, with bias and uncertainty reported as two separate numbers.

**Acceptance test.** Build synthetic records carrying a known sub-step delay, run the picker the campaign
intends to use, and report (a) the mean offset from the injected value, which is the bias, and (b) the
propagated or scattered uncertainty. The interpolation resolution is never an error bar; it is a property
of the grid. Pass condition: the bias-corrected uncertainty is smaller than the per-pair T_beta of the
strictest pair actually admitted — 1.5960 steps peak-to-peak for 60–120 (Part 1 §6.2, §6.3); if 18–60 is
ever admitted its 1.1171 steps peak-to-peak applies instead and the gate tightens by that substitution
alone. Real-tone records additionally carry the mandatory image-bias correction of Part 1 §6.6 (3.8879 deg
mean; meandering, 2.4747 deg), applied and printed, not described.

**Passing licenses.** Quoting a phase difference with a bias-corrected bar, and evaluating the Part 1 §6.4
gate rule against that bar.

**Passing does NOT license.** Reading a deterministic solver's exact reproducibility as phase accuracy —
reproducibility bounds nothing about the physics — and does not license treating an interpolation step as
an uncertainty.

### C5 — Settle and record-length criterion

**Requirement.** The analysis window must be settled to a stated fraction of its asymptotic value, and the
truncation residual must be estimated and reported; it is never assumed zero.

**Acceptance test.** For the record in hand, print the settle lengths Part 1 §6.2 already carries (10525 /
18506 / 18964 steps at the 60 / 120 / 200 GHz operating points), the window actually available converted to
steps and to time, and an estimate of the residual left by truncation with its bar. Pass condition: the
window is at or beyond the settle length for that operating point, or the residual is bounded below the
tolerance the gate is being asked to judge — stated as an explicit comparison.

**Passing licenses.** Treating the record's tail as settled for the quantity being fitted, for the
operating point named.

**Passing does NOT license.** Using whatever window the run happens to provide; reporting a settled-looking
fit without the residual number; or shrinking the window silently when the required length is unavailable.
If the length is not there, state the required length and either shorten the claim or move to the CW
alternative of Part 1 §6.6.

### C6 — Propagation-constant qualification (Level 2 prerequisite only)

**Requirement.** Level 2 requires a propagation constant qualified by a route independent of the reflection
record being referred: alpha and beta each measured with uncertainty, not jointly fitted out of the same
data.

**Acceptance test.** Report alpha and beta from routes independent of the referral — two-plane phase
progression for beta, a transmission or calorimetric route for alpha — each with a bar, then compare the
fitted alpha_hat against them. Pass condition: agreement inside the combined bars, or disagreement reported
as a failure of the referral; dof and chi-squared printed with every fit, as Part 1 §5.2 already requires.

**Passing licenses.** Level 2 referral of Gamma_loc(x_s) to x_0 (Part 1 §5.1) for the band and
cross-section qualified, and nothing else.

**Passing does NOT license.** Level 1 — C6 is not a Level 1 prerequisite — and it does not license the
circular construction v1 used: a joint fit of alpha from a reflection-only record. Concretely, alpha_hat =
−16.015911 ± 0.907628 m^-1 with chi2/dof 6.62634 on dof 1 against 3 on dof 2 is the circularity named in
Part 1 §5.3, not a qualification.

### C7 — Opt-in terminated-port source with a defensible R_src

**Requirement.** A terminated-port source is opt-in. Its R_src must be justified by a number, a physical
basis and an uncertainty. The default remains PEC.

**Acceptance test.** For any run using a terminated source, print R_src with a bar and the physical basis
for that value; run the same case with the PEC default and print the shift in |Gamma| between them. Pass
condition: both runs printed, R_src justified, shift bounded and reported as its own term.

**Passing licenses.** Using a terminated source for runs whose source reflection is characterised under C8.

**Passing does NOT license.** Assuming R_src = 0, assuming a matched source, or quoting any Gamma from such
a run before the C8 measurement exists.

### C8 — Direct measurement of source reflection at the port plane

**Requirement.** The source reflection at the port plane is measured directly, with uncertainty. It is
never inferred from a fit residual.

**Acceptance test.** Drive the source into a known termination at the port plane and measure the reflected
wave at that plane with the C1 probe pair; report magnitude and phase with bars and name the record. Pass
condition: the measurement, its bars, and its defining record are all printed.

**Passing licenses.** Correcting a Gamma for source mismatch, the correction carried as its own term with
its own bar.

**Passing does NOT license.** Inverting a fit residual to recover a source reflection, or reporting a Gamma
"corrected" by a source term that was never measured.

### C9 — PEC control re-pass under the NEW instrument

**Requirement.** The PEC control — |Gamma| = 1, phase = pi — must be re-passed under the new acquisition
path. It is not inherited from the frozen runs.

**Acceptance test.** Run the short-circuit control on the new path and report |Gamma| and phase with bars
against the ideal values; print the frozen runs' control numbers beside it as context only. Pass condition:
the new numbers meet the declared bars, and the comparison is printed as comparison.

**Passing licenses.** Trusting the instrument's absolute magnitude and phase calibration at the port plane
for the band controlled.

**Passing does NOT license.** Reusing the frozen control as evidence for the new path, or reporting the
control itself as a measurement result.

### C10 — PML validation

**Requirement.** Any absorbing-boundary claim requires validation of the boundary's reflection against a
known load over a stated band, with uncertainty. No PML claim is permitted before it passes; this gate is
gated behind C1–C9 because the residual is measured with the very instrument those gates qualify.

**Acceptance test.** Place a known load, run the domain with the absorbing boundary in place, and report
the residual reflection per frequency across the stated band with bars. Pass condition: the residual stands
below the tolerance the intended claim needs, stated per frequency and stated band-wide.

**Passing licenses.** A PML statement bounded by the validated band and level — and nothing wider.

**Passing does NOT license.** Any PML conclusion outside the validated band, any PML claim carried over
from the frozen runs (Part 1 §1.5, P-3), or using an unvalidated boundary to justify a truncation inside a
measurement run.

**Closing rule.** A passing code test is not a validated measurement. Every acceptance test above is a
procedure plus a stated pass condition, and a gate passes only when that procedure runs on a record and the
outcome is reported — record named, numbers printed, bars attached. A green unit test proves the code path
executes; it proves nothing about what the instrument measures. No gate in this section is passed by
argument, by inheritance, or by review alone.

## 8. Acquisition requirements

A record either carries these items or it is not eligible. The table is the eligibility screen; the prose
below it is the reasoning, and it is deliberately short.

| Item | Why the protocol needs it | What the record must carry | If absent |
| --- | --- | --- | --- |
| Paired probes per station plane (V and I, or E and H) | Gamma is a two-probe construct; C1 | both traces, one step grid, one time origin | plane unusable; no Gamma at that plane |
| Incident waveform as launched at the port plane | separation needs a reference; C3, §10.3 | full-length incident trace plus the launch step index | record NOT ELIGIBLE |
| Full settle length | C5 needs a settled window and a truncation residual | total steps run; settle computation per operating point | record NOT ELIGIBLE if shorter than settle |
| Window definition, in samples | a window that cannot be reproduced is not a measurement | start and stop sample indices; rounding rule (§10.5) | window not reproducible; result not quotable |
| dt, f_pulse, solver settings | phase only means something in degrees against a known grid | full configuration plus the commit it ran from | phase not quantifiable; results unquotable |
| Noise and repeat characterisation | §9 bars cannot be built after the fact | repeat runs or an injected-noise study at the same settings | bars unbounded; result unquotable |

**Paired probes.** One probe per plane admits no separation. The pairing is not a preference about
instrumentation; it is the algebra: with V alone there is one equation and two unknowns, one per travelling
wave.

**Incident waveform.** The launched waveform is the reference against which the reflected content is
identified. It cannot be reconstructed after the fact from the same record that is being fitted without
assuming the answer, which is what Part 1 §5.3 records about the frozen attempt.

**Settle length.** Part 1 §6.2 already states what settling costs at each operating point (10525 / 18506 /
18964 steps at 60 / 120 / 200 GHz). A record shorter than that has no settled window at that point, and no
amount of fitting repairs it.

**Window definition.** Two analysts must be able to select the same samples from the record alone — hence
the sample indices, the rounding rule and the printed sample-to-time conversion, all three (§10.5).

**Instrument settings.** Phase comparisons in this protocol are stated in degrees against a step worth
1.067072 deg at dt 5.084199652082656e-13 s and f_pulse 5.83e9 (Part 1 §6.2). Without dt and f_pulse the
degrees are unverifiable.

**Noise and repeat.** The uncertainty of §9 has to come from somewhere that is not the fit residual of the
same data.

**Closing rule.** A record lacking the incident waveform, or lacking paired probes at a station plane, is
NOT ELIGIBLE and may not be analysed by this protocol — not with caveats, not as a preliminary, not in an
appendix. The frozen v1 records are not eligible: they lack the launched incident waveform as a stored
reference and they lack paired V and I at a plane in the sense C1 requires. Their numbers stay quotable
only in the frozen, labelled way Part 1 §2.4 fixes (P-5), never as campaign data.

## 9. Uncertainty reporting

**Every complex quantity carries a complex uncertainty.** Magnitude and phase with their bars and the
covariance between them, or real and imaginary parts with their covariance. A magnitude without a phase
bar, or a phase without a magnitude bar, is half a measurement and is not reported as a whole one.

**Every bound names its coverage** — standard, 2-sigma or peak-to-peak. A bare number is not a bound. This
is why Part 1 §6.3 fixes the peak-to-peak convention for delta t and why Part 1 §6.2 prints delta T_max
beside its step equivalent: the same quantity in two units at one coverage, so the reader never has to
guess which coverage was meant.

**Correlated samples are not independent samples.** Where samples are correlated, report the effective
sample size alongside the raw count and follow the covariance rule already stated in Part 1 §4.6: errors
correlated between stations are reported as a covariance, not as independent bars. In any fit, dof = N − p
with N the effective count and p named (Part 1 §5.2 requires dof and chi-squared printed with every fit).

**Bias is not uncertainty.** Bias is a mean offset that correction removes; uncertainty is what survives
the correction. Both are printed, separately, always — the C4 gate is written that way for the same reason.

**An unquantified value is not a result.** Not a provisional result, not an indicative result. It is a
number awaiting a bar.

**The deterministic-solver trap.** A deterministic solver reproduces a number exactly, and that exactness
is not an uncertainty on the physics. Re-running the same configuration returns the same digits because the
arithmetic is deterministic, not because the measurement is exact. Uncertainty here comes from the method
(which separation route, C3), the window (settle and truncation, C5), the impedance definition (C2), the
picker (bias, C4) and the model (discretisation, boundary condition, source termination, C7–C10).
Run-to-run scatter measures none of those, and a zero scatter is evidence about the solver's determinism,
not about the measurement.

## 10. Resolution of the five ambiguities

Each of the five was left open by the v1 protocol and each one moves numbers when it is resolved
differently. They are resolved here once, and the wording given is the wording downstream records must
carry.

### 10.1 Sign of alpha and the wave convention

**Ambiguity.** Whether a forward wave runs as exp(-gamma x) or exp(+gamma x), and therefore what sign beta
takes in any reported phase slope and what sign alpha takes in any reported decay.

**Resolution.** exp(+j omega t) throughout. Forward wave exp(-gamma x). gamma = alpha + j beta, with alpha
>= 0 for a passive medium. +x runs from source to termination. Under the opposite exponent convention beta
flips sign — the phase slope reverses — while alpha stays positive by passivity; the two conventions
therefore disagree in the imaginary part of every quoted gamma and in the sign of every quoted phase slope.

**Wording for downstream records.** "Time convention exp(+j omega t). Propagation exp(-gamma x) in +x,
source to termination. gamma = alpha + j beta, alpha >= 0." No result carrying gamma or beta is quotable
without this line adjacent to it.

### 10.2 Common phase reference

**Ambiguity.** Phase measured relative to what, and on which branch.

**Resolution.** The common time origin is step 0 of that run, for every station plane in that run; no plane
is re-zeroed to its own arrival. Phasors use exp(+j omega t). Unwrapping is nearest-neighbour and requires
|delta phi| < pi between adjacent frequencies, and the branch actually chosen is stated rather than
implied. The phase of a ratio is the difference of the unwrapped phases, never the wrapped difference — the
wrapped difference is a modulo-2pi artefact and Part 1 §6.1 says why it cannot be used as a measurement.

**Wording for downstream records.** "Phase reference: step 0 of run <id>. Unwrapping: nearest-neighbour,
adjacent-frequency step < pi, branch stated. Ratio phases formed as differences of unwrapped phases."

### 10.3 Taper alignment

**Ambiguity.** Whether the incident and reflected templates are aligned to one shared reference or each to
its own window.

**Resolution.** Each template is aligned INDEPENDENTLY to its own window centre, the centre being the peak
of the analytic (Hilbert) envelope of that template. This is the resolution of the v1 O2 defect: a shared
alignment reference produced that defect, and the remedy is per-window alignment, not a better shared
reference.

**Wording for downstream records.** "Template alignment: per-window, centre = peak of the analytic envelope
of that template; incident and reflected aligned independently." A record claiming O2-class alignment with
a single reference is mis-aligned by construction.

### 10.4 Standard-error convention

**Ambiguity.** What sigma denotes, what counts as dof, and how correlation enters.

**Resolution.** Linearised normal-matrix estimator; sigma^2 taken from the residual variance; dof = N − p
with N and p named at every use; correlation and effective sample size handled as §9 requires and Part 1
§4.6 already states.

**Wording for downstream records.** "Errors: linearised normal-matrix estimator; sigma^2 from residual
variance; dof = N − p with N = <>, p = <>; coverage standard unless labelled; correlated samples reported
with effective sample size."

### 10.5 Window rounding

**Ambiguity.** How a computed window edge maps onto a sample index, and where the sub-step remainder goes.

**Resolution.** Round half up on the sample index. Print the sample-to-time conversion beside every window
number — one step is 1.067072 deg at dt 5.084199652082656e-13 s and f_pulse 5.83e9, and 1 ps = 2.098800
deg, 1 deg = 0.476463 ps (Part 1 §6.2). Carry any sub-step offset explicitly as its own term. Never absorb
a sub-step offset into an uncertainty and never absorb it into a fitted delay.

**Wording for downstream records.** "Window: samples [a, b], round half up on the index; sample-to-time
conversion printed beside it; sub-step offset carried as a separate term <value>."

## 11. Prohibitions

These continue the P-series of Part 1 §2.4 and carry the same force: a prohibition is not a preference, and
no result is reported that violates one. P-1 to P-6 stand as written there.

- **P-7** No host campaign is authorised by this document. Not a pilot, not a single-plane trial, not "just
  to see". A campaign run requires the gates that qualify it (§12, step 8), and this document authorises no
  solve of any kind.
- **P-8** No validated PML claim may be made before C10 passes. Any statement about the absorbing boundary
  remains a statement about an unvalidated boundary until the residual reflection it leaves has been
  measured against a known load over a stated band with a bar.
- **P-9** No threshold in this document may be tuned from the frozen v1 records. The tolerances come from
  Part 1 §6.2 and the artefacts it cites; where a frozen number informs a threshold it does so as a stated
  requirement, never as a fitting target, and never as "the value that made v1 look right". This repeats
  Part 1's P-4 deliberately: it is the prohibition most likely to be broken quietly.
- **P-10** S-parameters are out of scope until after C9. No S11, no extraction, no de-embedding, no renamed
  S-parameter under a different symbol. A one-port reflection coefficient at a named plane, formed from
  paired probes and a named impedance definition, is the entire claim space of this document.
- **P-11** The retirement of the 1-D two-way exponential magnitude referral (Part 1 §2.1) must not be
  reported as a failure of 1-D propagation as physics. The model failed as a measurement method, not as
  physics (Part 1 §2.2); propagation-based referral survives as physics and remains a legitimate route
  (Part 1 §2.3). Any report that turns the retirement into a statement about the physics misreports this
  document.

## 12. Milestone sequence

No round-4 sequencing ruling was recovered from the repository — searches for `round-4` under `docs/` and
`evidence/`, and for anything resembling a milestone list, returned nothing usable — so the sequence below
is the implementer's own mapping onto the gates of §7, offered as a plan of work and not as a transcription
of anyone's ruling.

1. Freeze this measurement architecture and prospective protocol -> gate none; it is the prerequisite for
   every gate below, and it authorises nothing by itself (P-7).
2. Build probe pairing and synchronisation: both probes per plane, one grid, one time origin -> gate C1.
3. Fix the impedance definition for the cross-section sampled and report the two candidate impedances with
   the sensitivity shift -> gate C2; depends on C1.
4. Build the known-Gamma synthetic harness, three cases, reported separately -> gate C3; depends on C1 and
   C2.
5. Characterise the picker on synthetic fractional delays, bias and uncertainty apart, image-bias
   correction applied -> gate C4; depends on C1 and C3.
6. Build the settle and window analysis path, with the truncation residual estimated and printed -> gate
   C5; depends on C3.
7. Run the controls under the new path: PEC short-circuit control; terminated-port source with justified
   R_src; direct source-reflection measurement -> gates C9, C7, C8; depends on C1–C4.
8. Acquire the first eligible records under §8, and only those -> no new gate; this is the first point at
   which a host campaign is authorised at all, and only for the quantities whose qualifying gates have
   passed (P-7).
9. Qualify the propagation constant by an independent route, then refer to x_0 -> gate C6; depends on the
   records of step 8 and on C5.
10. Validate the absorbing boundary against a known load over a stated band -> gate C10; depends on C1–C9,
    because the residual is measured with the instrument they qualify.

Two properties of the sequence matter more than its numbering. The gates come before the campaign: steps
2–7 are instrument work, and step 8 is the first record acquisition, so no campaign record can precede the
gates that make it interpretable. And the sequence is not a schedule — a gate that fails sends the work
back to its own step, not forward with a caveat.

## 13. What this document cannot do

- **It cannot make v1 pass.** The v1 attempt failed for the reasons recorded in Part 1 §2.1–2.2 and §5.3,
  and its records still carry those defects. Nothing here re-analyses them; they remain frozen, cited, and
  labelled.
- **It establishes no capability by itself.** Every gate in §7 is a procedure with a pass condition. A
  procedure executed zero times is a plan, not a capability, and this document has executed nothing.
- **It is prospective and unexecuted until a separate execution report exists.** Until that report exists,
  every quantity here is a target rather than a result, and the frozen numbers keep the "unvalidated"
  labelling Part 1 §2.4 (P-5) fixes for them.
- **It does not supersede the frozen versions.** The earlier protocol and its artefacts are cited, never
  replaced. Where this document and a frozen record disagree, this document governs what a new run does;
  the frozen numbers keep their old labels and their old scope.
- **It does not authorise a solve, a host campaign, or any S-parameter extraction** (P-7, P-10). It
  authorises one thing: the instrument work of §12 steps 2–7.
- **It does not say what the line's Gamma is.** It says what must be true before a Gamma may be quoted, and
  which definitions, conventions and bars such a Gamma would have to carry with it.

### Open items requiring theory review

1. **The template-fit route (Part 1 §6.6).** Implementer-proposed, not reviewed. Whether it can reach the
   C4 bar without importing the very alignment assumption §10.3 removes is an open theoretical question;
   until it is reviewed it is a candidate route, not a selected one, and no gate may be written against it
   alone.
2. **Re-admission of the conditional 18–60 pair.** The frozen runs made the pair conditional and never
   evaluated it (Part 1 §6.9), so its 1.192 deg — 1.1171 steps peak-to-peak — is carried but unused. It is
   the strictest T_beta of the three pairs, and re-admitting it tightens the phase gate materially for a
   band the existing evidence never covered. Whether the conditioning that excluded it is ever satisfiable,
   or whether the pair is excluded permanently, is a theory decision this document does not make.
