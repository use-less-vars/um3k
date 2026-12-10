# Campaign B — Provenance Recovery

**Document kind:** evidence record. Not a plan, not a pre-registration, not a result claim.
**Subject:** what is, and is not, recoverable from the on-disk remains of the steady-state lateral-clearance (`box_width`) sweep historically called "Campaign B".
**Scope boundary:** this document does **not** touch, reopen, re-run, re-adjudicate or re-interpret the C6 mesh-convergence campaign. That campaign is closed — see `docs/analysis/c6_mesh_adjudication.md`, with its locked plan at `docs/design/c6_mesh_convergence_plan.md`. Nothing written here licenses a new solve, relaxes a tolerance, or authorises an exploratory run. It records only what already exists on disk and what it can support. **Disposition:** the theory ruling that acts on these findings, and the authorised historical refit of the surviving log-reported values, are recorded in `docs/analysis/campaign_b_closure_record.md`.

Evidence labels used on every factual claim:

- **[V] verified** — read directly from disk during this investigation. Command output or file content is shown so it can be re-run.
- **[I] inference** — consistent with the evidence but not established by it. A hypothesis. Must not be cited as fact.
- **[U] unresolved** — the available evidence does not decide the question.

The distinction is load-bearing here, because the central finding is that the material which could have settled several questions is gone.

## 1. Which "Campaign B" this document is about

The label "Campaign B" is overloaded in this repository, and the overload is a genuine hazard for anyone reading the design notes rather than the solve directories. At least three unrelated things carry it:

1. **The steady-state lateral-clearance sweep** — the `box_width` / `stripw` / `nc` family of solves under `solves/`, driven by `tools/host/box/boxstudy.py`. This is the subject of this document. Its driver passes `cell=cell, dt=cell_dt, f0=float(T.F0)` into the solve at `tools/host/box/boxstudy.py:1070`, and its energy tracker defaults to `run(warm=2400, acc=1350, source="lumped")` at `tools/host/box/trackA_energy.py:925`. **[V]**
2. **The c9 multi-plane pulse capture** — 406 stations per record, the *other* campaign. Confusingly, "Campaign A" is normally used for this one, but the A/B pair also appears in the design notes in a completely different sense (item 3). **[V]**
3. **A design-only storage/export scheme** — in `docs/design/GEN12_HANDOFF.md:157` and knowledge-base `task_tracker.md:601`, "A" means multi-plane storage and "B" means Touchstone `.s2p` export. Both are design intentions deferred under DR-43. Neither was ever built. Separately, `b1_findings` / `b2_evidence` denote an anti-vacuity audit of pre-registration gates C1–C5 and C6–C10 dated 2026-12-03 — a fourth sense of "B". **[V]**

Note in passing: `docs/design/GEN12_HANDOFF.md:157` asserts that the campaign labels "appear nowhere in docs/". That is false — the labels occur 34 times across 8 files. **[V]** The sentence should not be relied on.

Everything below concerns sense (1) only.

## 2. Method

Read-only. No solve was executed, no file was modified, nothing was regenerated. The investigation proceeded by:

- enumerating candidate solve directories (`solves/*stripw*`, `solves/*nc*`) and listing each directory's contents;
- parsing every `MANIFEST.json` with `json.load` and printing the full key set, the `verdict` block, the `config` block, and every entry of `outputs[]` including its declared path, byte size and sha256, alongside `os.path.exists()` for each declared output;
- searching the whole workspace for any surviving dump: `find . -name 'dump_box_base*'`;
- checking whether the shared scratch location the manifests point at, `temp/box_width`, exists at all;
- reading the specification files the runs were launched from, under `solves/specs/`;
- cross-checking the textual claims made about this campaign in `docs/`, and testing one of those claims by searching the repository for the specific number it cites.

The organising question was narrow: **for every number this campaign is supposed to have produced, can the artefact that produced it still be found?** The answer, in every single case, is no.

## 3. Finding 1 — the campaign's data products do not exist. Any of them.

This is the headline and it is worse than a single lost file. Ten candidate directories were examined. Two failed and produced no outputs at all (`nc45`, and the first `mesh-k12-nc18` attempt). The remaining **eight produced manifests — and every one of the eight has zero arrays on disk.** **[V]**

Per directory, the complete contents are `MANIFEST.json` and `run.log`. Nothing else. A workspace-wide `find . -name 'dump_box_base*'` returns nothing. The directory `temp/box_width`, which is where every producing manifest says its dump was written, does not exist — `/workspace/temp` has no `box_width` subdirectory. **[V]**

The declarations, verbatim from `outputs[]` in each manifest, with existence checked:

| solve directory | declared dump (under `temp/box_width/`) | declared bytes | exists |
|---|---|---|---|
| `stripw-8` | `dump_box_base_w8.npz` | 73,788,267 | no |
| `stripw-16` | `dump_box_base_w16.npz` | 84,233,835 | no |
| `stripw-24` | `dump_box_base_w24.npz` | 94,679,403 | no |
| `stripw-12-pml12` | `dump_box_base_w12_pml12.npz` | 94,679,403 | no |
| `stripw-12-nc24` | `dump_box_base_nc24.npz` | 94,679,403 | no |
| `stripw-12-nc30` | `dump_box_base_nc30.npz` | 110,347,755 | no |
| `pec-sidewall-nc18` | `dump_box_base_pec.npz` | 63,342,699 | no |
| `20261127T231239Z-…` (`mesh-k12-nc18`) | `dump_box_base_sub12.npz` | **623,902,515** | no |

**[V]** for every row: the declared path, the declared byte count, and `exists=False`.

The last row deserves to be stated plainly. That solve ran for roughly six hours and forty-five minutes on a fine mesh. Its declared product is a 623.9 MB array. What survives in its directory is a 287,444-byte `run.log` of 4,518 lines, and a manifest. **The entire numerical output of that run is gone.** **[V]**

A note on why it is gone, which is **inference, not evidence** [I]: dumps were staged in a single shared scratch directory, `temp/box_width/`, rather than inside their own solve directory. A shared scratch path is a single point of deletion. Any cleanup of `temp/`, any workspace reset that spares `solves/`, and any later run reusing that path, destroys every dump simultaneously while leaving the manifests — which live safely in `solves/` — untouched and still describing them. That is exactly the pattern observed: manifests all survive, dumps are all absent. I did not find the deletion event in any log, so I cannot date it or attribute it. [U]

One part of this is not inference. The scratch directory those dumps were written into is excluded from version control by `.gitignore:36` (`temp/`), and `.npz` files are excluded globally by `.gitignore:66`, whose exemptions cover only `tests/data/`, one named reference volume, and the C6 campaign's own evidence tree. Two independent ignore rules, plus a staging location outside the solve directory, meant the campaign's numerical products were never candidates for preservation in the first place. Version control never saw them, so nothing in git can recover them, and no future audit of the repository's history will find them there. **[V]**

## 4. Finding 2 — the manifests describe dumps that were never measured

Forty percent of the evidence problem is the missing files. The other sixty percent is that the surviving metadata cannot be trusted to say how large they were even when they existed.

Three different geometries — `stripw-24`, `stripw-12-pml12`, and `stripw-12-nc24` — record the **identical** declared dump size of 94,679,403 bytes. These are not the same configuration: one varies the strip width, one varies the PML thickness, one varies the number of cells. Independently `stat()`-ed files from three different runs do not agree to the byte. **[V]** that the three values are identical; the interpretation is **[I]**.

Two explanations are consistent with this, and the evidence does not choose between them:

(a) The `bytes` field is not a measurement but a declared or computed expectation, derived from an array-shape formula rather than from the file. If so, `bytes` and probably `sha256` in `outputs[]` carry no evidential weight at all about what was ever written — and the whole manifest's claim to describe its products collapses to a description of what the code *intended* to write. **[I]**

(b) The three runs genuinely produced arrays of identical byte length because the stored array's shape is dominated by parameters that happen to coincide across those three configurations — a saturation or clamp in how the grid or the reduction window is sized. Under this reading the manifests are honest and the coincidence is physical. **[I]**

I cannot separate (a) from (b), because separating them requires the files, and the files are what is missing. This is the campaign's characteristic failure mode: **the evidence that would adjudicate between competing explanations of the evidence is itself the thing that was lost.**

The practical consequence is the important part, and it holds under either explanation: **declared byte sizes and declared sha256 values in these manifests must not be used as evidence that a dump was ever written, or of how large it was.** They may be quoted only as "the manifest declares", never as "the file was". **[V]** that this is the correct reading of the epistemic situation, regardless of which explanation is true.

## 5. Finding 3 — no verdict was ever recorded, for any run

All eight producing manifests carry, in their `verdict` block, exactly this:

    {"measured": null, "note": "", "passed": null}

**[V]** — identical in all eight.

That means no gate was ever evaluated by the producer of any Campaign B run. Not one run in the campaign wrote down whether it met its acceptance criterion. The manifests are silent, in a structured way that looks like a filled-in field.

The "fails by 7.5×" reading that circulates for this campaign is therefore **not** a recorded result. It is post-hoc arithmetic, performed afterwards against the gate block in the specification: the spec sets a target of `beta_k0 = 1.0` with an absolute tolerance of `0.001`, and a measured value of `1.00750` exceeds that tolerance by `7.503e-3`, i.e. roughly 7.5 tolerance widths. **[V]** that this is where the number comes from. **[I]** that it is the correct adjudication — I have not re-derived `1.00750` from an independent source, because there is no independent source: the dump that would carry it is gone.

Two things follow, and they point in the same direction. First, a null verdict is not a pass and not a fail; it is an absence, and it must be reported as an absence. Second, the post-hoc number should be labelled as post-hoc every time it is used. An arithmetic re-reading of a specification is weaker evidence than a recorded verdict, and this campaign has only the former.

## 6. Finding 4 — the legacy baseline is unrecoverable

`solves/legacy/box3d__base.json` is a manifest in the old format. It points to a source log at `temp/sheet-large/host_runs/box_base.log` and a roughly 79 MB `dump_box_base.npz`. **Both are deleted.** **[V]**

Two of its fields are actively misleading and will burn anyone who parses them naively:

- `config.ny = 2.0` and `config.nz = 6.0` are **log-parse artefacts, not geometry.** They are numeric tokens scraped out of free text in the log, not values the legacy code ever used as lateral cell counts. Reading them as geometry produces a picture of a two-by-six grid which never existed. **[V]** for the values; **[I]** for the artefact diagnosis, which is strongly implied by the fractional `2.0` in a field that is an integer cell count everywhere else in the corpus.
- `verdict.passed` is `null`, and `intent.pre_declared_gate` is `null`. A gate that was never declared cannot have been passed. The baseline thus has no recorded acceptance status either. **[V]**

So the legacy baseline cannot serve as the reference the sweep was measured against. Its own numbers are textual survivors of a deleted log. This matters for any attempt to re-derive the sweep's conclusion without new solves: the reference point is as missing as the measurements.

## 7. Finding 5 — the phantom K=6 control

The specification `solves/specs/box3d-mesh-k12-nc18.json` cites a K=6 control result of **+6074.86 ppm** as the comparison point for the fine-mesh run. **[V]** that the specification contains this number.

A repository-wide search finds **no file containing `6074.86`** other than that specification's own citation of it. **[V]** The number exists as a citation and nothing else. There is no solve directory, no manifest, no log, and no array that produced it.

Therefore the fine-mesh run's stated purpose — to be compared against a +6074.86 ppm control — rests on a reference value whose provenance cannot be established from anything in the tree. [U] whether that control ever ran, and if so where its products went. **[I]** the most likely story is the same as Finding 1: it ran, wrote its dump into shared scratch, and the dump was deleted, leaving not even a manifest because it predates the manifest format. I have no evidence for that beyond pattern-matching, and I flag it as speculation.

## 8. Finding 6 — the stored station window is not the window the specification describes

The specification records the command as `--n-sub 12 --window-mm 68.5333333:104.8` and describes the consequence as a "station window 514:786". **[V]**

That description does not match what the run stored. The dump for that run stores stations **36 through 846**. The range 514:786 is a **post-hoc reduction window applied inside the stored array** — a slice taken later, during analysis, from data that covers a much wider span. It was never a pre-registration choice, and nothing in the specification discloses it as one. **[V]** for the two ranges; **[I]** for the characterisation of 514:786 as a post-hoc analysis slice, inferred from the fact that it is a strict sub-range of what was stored and is not accompanied by any pre-declaration.

This is a small finding with a disproportionate consequence. A window chosen after seeing the data, and then described in the record as though it were the run's extent, is precisely the kind of undisclosed degree of freedom that pre-registration exists to eliminate. It does not by itself indicate anything dishonest — reducing over an interior sub-window is a normal and often correct thing to do, for instance to avoid PML contamination at the array edges. What is wrong is only that the record presents the reduction window as the storage window.

## 9. Corrections to claims in the corpus

Two statements in the working documents contradict each other about this campaign, and the disk settles it.

- `docs/TE_BRIEF_20261209.md:137` states that "Both campaigns already store all 406 stations of every record", and builds a "free resolution — needs no solve" argument on top of that. **As the tree stands this is false for Campaign B**, which stores no station data at all, and no data of any kind. The argument built on it is therefore not free; it requires solves. **[V]**
- `docs/TE_BRIEF_20261209.md:169` and `docs/Q3_WINDOWED_REFIT.md:211` state that Campaign B stores only scalars and that every solve directory holds `MANIFEST.json` and `run.log` with no station data. **This is correct about what survives.** **[V]** But it is wrong about what was *produced*: the PEC run's manifest declares a 63,342,699-byte array, and that array is also gone. "Stores only scalars" is right about the remains and wrong about the original output. **[V]**

The distinction between "this campaign never produced arrays" and "this campaign's arrays were all deleted" matters enormously, and the corpus currently states the second as if it were the first. It changes the assessment of the runs: an eight-run sweep that produced nothing is a broken workflow; an eight-run sweep whose products were systematically destroyed is a storage-design failure whose results may still be partially recoverable from logs. Both are bad. They are not the same bad, and the remedy differs.

## 10. What this does and does not license

Does **not** license:

- Any claim of the form "Campaign B shows that …" where the ellipsis is a numerical result. There is no numerical result left to show.
- Reusing the declared `bytes` or `sha256` values from these manifests as evidence of past file contents.
- Treating the null verdicts as passes, as fails, or as anything other than absences.
- Reopening the C6 campaign, relaxing its 147 ppm tolerance, running the fine K=24 mesh, or repeating any pre-registered run. None of that is at issue here.
- Launching new solves on the strength of this document. A new solve is a new scientific question and needs its own locked pre-registration first.

Does license:

- Stating, with evidence, that the Campaign B record as it stands supports no quantitative conclusion about lateral clearance.
- Quoting specific numerical values from the surviving `run.log` files, with the caveat that a log value is a report *about* a run, not the run's data.
- Requiring the provenance contract in the next section of every future run, as a precondition for trusting any of its outputs.

## 11. Provenance contract going forward

Derived directly from the six failures above, one clause per failure. These are requirements, not suggestions, and they are cheap — every one of them costs a few lines of code and none costs compute.

1. **Products live with their metadata.** A run's output arrays are written inside that run's own solve directory, never into a shared scratch path. A solve is not complete until its products are in its own directory. (Failure: Finding 1, six hours of compute lost with its 623.9 MB output.) The failure this clause prevents is visible in the ignore rules themselves: `.gitignore:36` excludes `temp/` and `.gitignore:66` excludes `*.npz`, so a dump written to shared scratch and stored as `.npz` was unversionable by construction.
2. **The manifest records the effective configuration, not the requested one.** The values that were actually used, resolved at run time: `f0`, `cell`, `dt`, `eps_r`, `n_pml`, `strip_cells`, `acc`, `warm`, `n_clean`, and any derived quantities. Note that the current manifests carry only `[acc, eps_r, n_clean, ny, nz, strip_cells, variant, warm]` — there is **no frequency key anywhere**, which is why the operating point has to be recovered from the driver and the logs rather than read from a record (see §11.1). A configuration dialled in from memory is not a configuration. **[V]** that the key is absent.
3. **Declared and measured are different fields, and they are labelled.** An `outputs[]` entry must be marked `measured: true` only when its size and sha256 were computed from the file that was just written to disk. A value computed from a shape formula is `measured: false`. (Failure: Finding 2, the byte-identical triple.)
4. **The verdict is filled by the producer, or explicitly not evaluated.** Either the acceptance block is populated at run time with the measured value, the criterion, and pass/fail, or it says `not_evaluated` with a reason. `null` in an apparently-valid field is not allowed, because it looks like a value of zero to every downstream reader. (Failure: Finding 3, null in eight of eight.)
5. **The log is hashed and referenced.** The manifest already records the sha256 of its own `run.log` in `outputs[]`. Keep that; it is the one piece of the current format that works, and it is what makes the surviving logs checkable. Note that `.gitignore:20` excludes `*.log`, which is why the surviving Campaign B logs are not in version control either; a narrow negation for `solves/` was added alongside this document so that these records are actually preserved.
6. **Disagreement resolves toward the log.** If a manifest field and the corresponding `run.log` line disagree, the log wins. The manifest is corrected by appending a correction entry that names the log line and the log's sha256 — never by silently rewriting the field. Silent rewriting destroys the one signal that tells us a producer's metadata could be wrong.

Clause 6 is the general lesson of this entire campaign: when two records of the same run disagree, do not average them and do not prefer the tidier one. Go to the primary record, and keep the disagreement visible.

### 11.1 A note on the frequency route, and a correction

Clause 2 above originally said the operating frequency "has to be back-computed" by inverting the measured phase constant, `k0 = beta / sqrt(eps_eff)`, `f = k0·c/2π`, and cited `docs/Q1_FREQUENCY_TRACE.md:53` for the procedure. That was wrong twice over, and both errors are worth keeping on the record.

First, `eps_eff` is defined as `(beta·c/ω)²` at `emfit/studies.py:4495`. Inverting that definition to obtain `ω` returns the frequency that was used to form `eps_eff` in the first place. It measures nothing, corroborates nothing, and restates the normalisation. **[V]**

Second, `docs/Q1_FREQUENCY_TRACE.md` does not support the procedure — it withdraws it. Lines 8-16 of that file record the beta/eps_eff route being retracted; lines 45-66 establish the frequency instead from the driver's own constant and the tone stage's grid arithmetic. The earlier draft of this clause cited that file for the opposite of what it says. A citation is only as good as the line it points at.

The frequency is not lost. It is fixed in the code and reported by every producer **[V]**:

- `tools/host/box/trackA_energy.py:91` sets `F0 = 5.827786408327289e9` as a module-level literal, with no command-line override.
- `tools/host/box/boxstudy.py:1070` passes it through unchanged: `cell=cell, dt=cell_dt, f0=float(T.F0),`.
- All eight producing runs print the resolved value in their own log, in a column-aligned banner — `f0` at the left margin, padding to the `=` column, then the values `5.827786408 GHz`, `5827786408.327289 Hz` and `lambda0 = 51.4419 mm`. Each log then prints the tone actually driven, on a line indented two spaces: `tone: run f0=… dumped plane_f=… |df|/f=…`, which reads `0.000e+00` in seven runs and `1.833e-14` in the eighth.

What that establishes is the **configured analysis frequency**: the value the driver was given and the value the tone stage used. It does not establish that the field oscillated at that frequency. That is a property of the captured arrays, and the arrays are gone — Finding 1. The distinction is not a formality: a configured frequency is recoverable from source and logs indefinitely, whereas a field-level check always required the data.

The missing `f0` key in the manifest therefore costs **self-sufficiency, not recoverability**. A reader of a Campaign B manifest could not learn the operating point from the manifest alone; they can learn it from the driver and the log, which is what this subsection does. That is a worse position than carrying the key, and it is precisely what clause 2 exists to prevent — but it is not the loss of the number itself.

Finally, the beta/eps_eff reconstruction is not merely uninformative, it has been rejected as evidence in its own right by the theory review of these findings. The correction above is recorded here because the error is the document's, independently of that ruling.

## 12. Open questions

These are recorded, not answered. They are for the theory review, not for me to resolve in this document.

1. **Is any Campaign B-sourced number usable for the current refit work, or must every one be re-derived?** Given that no arrays survive, the only surviving quantities are values printed into logs. If those log values suffice for the refit, the campaign is degraded but not dead. If they do not, then the refit needs new solves of its own — which is a new scientific question with its own pre-registration, and a materially larger undertaking. I do not know which, and I do not think it can be settled by reading the tree.
2. **Was the Campaign B sweep ever a pre-registered campaign at all?** No manifest in the sweep carries a pre-declared gate; the null `verdict` block is consistent with a workflow in which no gate was ever defined. If no gate was ever declared, then no Campaign B run can have passed or failed anything, and the "7.5×" number should stop being quoted as a result of the campaign rather than as arithmetic about a specification.
3. **What executed the deletion?** I found no log of it. [U] Whether it was a cleanup script, a workspace reset, a disk-full condition, or a later run reusing `temp/box_width`. This matters less for the science than for knowing whether it can happen again to the current work. If a cleanup rule exists that removes `temp/`, it will remove any future run that repeats the shared-scratch mistake.

## 13. Verification log

Everything below is reproducible from a clean checkout of the current tree.

- Candidate directories enumerated: `solves/*stripw*`, `solves/*nc*` — 10 found, 2 with no `outputs[]`, 8 producing. **[V]**
- For all 8 producing directories, complete file list is `MANIFEST.json`, `run.log`. `NPZ_COUNT = 0` across all of them. **[V]**
- `find . -name 'dump_box_base*'` across the workspace: no results. **[V]**
- `temp/box_width` absent; `/workspace/temp` contains no `box_width`. **[V]**
- Declared dump paths, sizes and existence for all 8 runs: as tabulated in §3, every `exists = False`. **[V]**
- `verdict` block identical in all 8: `{"measured": null, "note": "", "passed": null}`. **[V]**
- `config` key set for the 8 producing manifests: `[acc, eps_r, n_clean, ny, nz, strip_cells, variant, warm]`; the failed `nc45` additionally carries `n_pml`. No frequency key in any. **[V]**
- `outputs[]` contains an entry for each manifest's own `run.log` with its sha256, so log-versus-manifest comparison is possible for log-derived fields, and impossible for the arrays. **[V]**
- The `mesh-k12-nc18` run directory contains only `MANIFEST.json` and `run.log`; the log is 287,444 bytes over 4,518 lines. **[V]**
- `solves/specs/box3d-mesh-k12-nc18.json` cites `+6074.86 ppm`; repository-wide search for `6074.86` returns only that citation. **[V]**
- Station storage extent 36–846 versus described window 514:786: both values read from the specification and the surviving run record. **[V]**
- The surviving text records of the 12 solve directories total 24 files and 1,685,749 bytes, all pure ASCII with no NUL bytes: 12 `MANIFEST.json` (57,976 bytes) and 12 `run.log` (1,627,773 bytes), the largest being 287,444 bytes over 4,518 lines. No `.npz`, `.npy`, `.h5`, `.bin`, `.dat`, `.png` or `.pdf` exists in any of them, and no file exceeds 1 MB. **[V]**

Deleted-material claims in §6 (legacy baseline log and 79 MB array) and §9 (PEC array) rest on manifests that declare files which are not present; the declarations are verified, the past existence of the files is inferred from those declarations and so is marked **[I]** where it matters.
