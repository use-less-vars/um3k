# RUNBOOK: host solves

Status: current. Written 2026-12-01, after Run 2 and Run 3 were both lost with zero output.
Scope: every solve launched on the host for this repository, from `tools/host/box/` or anywhere
else. Policy, not advice: section 3 is a gate. `/workspace` is the container view of the host
checkout `/home/jojo/PycharmProjects/EE`; paths below are repo-relative.

"Long run" is defined mechanically: pilot-derived wall time (section 4) above 1800 s, or more
than 2000 steps. Below that, a restart is cheap enough that resume is optional. Above it,
section 5 is mandatory.

---

## 1. The headline rule

**A long run may be launched only if it can be resumed; until it can be resumed, long runs are
forbidden.**

The operator's instruction, verbatim in intent: *"If we attempt a huge solve like this one, make
sure we don't do it wrong the first time and find out after 9 hours. Make sure host runs are
working, are worth their while. Make this a rule."*

Defence. The work we are willing to lose is the checkpoint interval, not the length of the run;
that is the only quantity a launcher can control, and it is the one that has been uncontrolled.
Section 2 records the uncontrolled case: two attempts, about 80,900 s of host time, zero dumps,
the question still unanswered. A launcher that cannot resume converts every interruption
(watchdog, OOM killer, session teardown, reboot) into a total loss, so the chance of getting an
answer becomes a function of the mean time between unrelated failures rather than of the run.

**Corollary, stated flatly: a run whose only failure mode is "start over from step 0" is not a
run, it is a bet.**

Current state of the code, for the avoidance of doubt: there is **no checkpoint and no resume**.
Nothing in `tools/host/box/boxstudy.py` writes mid-run state. The launcher prints `interrupted,
rerun the same command to resume` (`tools/host/box/dispersion_nsub12.sh:938`) and there is
nothing to resume from; that message is wrong today and must be treated as wrong until section
5's T1 passes. Until then the headline rule forbids long runs, and the correct answer to a
13-hour solve request is to build section 5 first.

---

## 2. The cost ledger

Both rows: same question (does the +29 ppm dispersion excess survive halving h, R1 invariant
versus R2 quartered), same config (n_sub 12, 880 x 96 x 66 = 5,575,680 cells, 4800 warm + 2700
guard + 2700 accumulate = 10,200 steps), same PEC box, same estimator.

| | Run 2 | Run 3 |
|---|---|---|
| Launched (UTC), launcher pid | 2026-11-30 04:00:17, 3844724 | 2026-11-30 13:52:10, 219474 |
| Budget the preamble claimed | MEASURED 30825 s | MEASURED 30825 s (same number, reused) |
| Actual wall | 32,994 s (9 h 9 m 54 s) | 47,906 s (13 h 18 m 26 s) |
| Estimate error | +7.0 % | +55.4 % |
| Reached | step 8900/10200 = 87.25 % | step 10075/10200 = 98.77 % |
| Distance from finish | 1300 steps | 125 steps, eta 594 s at the last progress line |
| Killed by | our launcher watchdog, fixed 180 s stall limit: `[stall] sub12: no new step count for 180 s (stall limit 180 s, last step 8900) -- TERMing pid 3844724` | external SIGKILL, exit 137: `[died]  sub12: the solve child left /proc and exited 137 after 47906 s (last step 10075)`, `-- the LAUNCHER did not kill it, so this is the solver ending, not a stall.` |
| Cause written down | yes: the watchdog could not tell "wedged" from "slowed"; fixed in commit 3c60e05 (two-key liveness, adaptive STALL_eff, `[hb]` heartbeats) | **UNKNOWN**: kernel OOM killer, systemd-oomd, or operator session teardown; one line of investigation outstanding |
| State at death | rss 5,768-5,993 MB, 4.5 cores, cpu advancing | state R, cpu advancing, cpu-silent 0 s, rss 5787 MB flat for hours, 4.5 cores |
| Recovered | **0 dumps, 0 reduce lines** | **0 dumps, 0 reduce lines** |
| **TOTAL** | **~80,900 s = ~22.5 h of host time, 0 dumps** | |

Two things the table cannot carry. `boxstudy.py` writes its `.npz` only at the very end
(`dump_box_base_sub12_pec_g2700.npz`, renamed from `.part.npz` only on a clean solve), so a run
interrupted at 98.77 % is worth exactly what a run that never started is worth. And the reduce
file `dispersion_nsub12_reduce.txt` is truncated at launch (`: >"$RED"`,
`tools/host/box/dispersion_nsub12.sh:942`); it is 0 bytes with a 2026-11-30 13:52 mtime and has
never held a line. There is no partial-result path anywhere in this chain.

---

## 3. Pre-flight gate

Every row must be satisfiable with an artefact before the launch command is issued. "Verified by"
is a command, a file path or a printed number, never a recollection. Any FAIL is a hard block.

| # | Requirement | Verified by |
|---|---|---|
| G1 | The question is written down, the decision rule pre-registered and dated earlier than the data. | The pre-registration file exists (e.g. `docs/report/TE_PREREG_NSUB12_20261201.md`), states both predictions as numbers with accept/reject bands, and its stated date precedes the first data line. Print path and date in the launch brief. |
| G2 | A checkpoint exists and has been proven by killing a short run and resuming it. | Section 5 T1 evidence: the hash of the resumed dump equals the hash of the uninterrupted dump of the same config, in one file with both hashes and the kill timestamp. A green unit test does not satisfy G2. |
| G3 | A pilot at the exact production config measured real s/step and real peak RSS, and the wall estimate comes from that pilot and nowhere else. | Pilot log path plus the arithmetic in the brief (pilot s/step x production steps, pilot peak VmHWM). The preamble's `MEASURED` line must cite the pilot file, not a nominal rate and not last run's number. |
| G4 | Both logs are named, and the watcher knows which one carries progress. | The brief prints `run.log` (heartbeats only) and the solver log path, and restates section 7. |
| G5 | An evidence-capture plan for the death case exists before launch, and the previous attempt's evidence is already copied. | `evidence/<attempt>/` exists, is non-empty, and holds copies of `run.log`, the solver log, the reduce file and any `.part.npz` (section 6). |
| G6 | Memory headroom is checked against measured peak, not estimated peak. | Print three numbers: pilot peak VmHWM, the launcher's kill ceiling, `MemAvailable`. Rule `1.25 x peak + 256 MB <= 0.9 x MemAvailable`; Run 3's ceiling came out 6902 MB against MemAvailable 8.11 GiB, with observed rss at 5787 MB. |
| G7 | Nobody has to guess whether it is advancing. | `STALL_eff` printed on the line it governs; solver log for step count, `run.log` for `[hb]` liveness, and the monitor command written in the brief. |
| G8 | The launch command and the resume command are the same command. | The brief prints both. If they differ, that is a defect: an operator under time pressure will use the wrong one. |

If a row cannot be met, the correct output is a written refusal. A refusal costs minutes;
section 2 cost 22.5 hours.

---

## 3a. G2 is now closeable

Section 1's rule was written when no checkpoint existed. One does: `boxstudy.py` takes
`--ckpt-dir`, `--ckpt-every` (default 250), `--ckpt-keep` (default 2) and `--resume`; storage in
`emfit/checkpoint.py`, resume wiring in `emfit/studies.py`, and the launcher side in
`tools/host/box/ckpt_launcher.patch`, applied by `apply_ckpt_patch.sh`, which refuses to patch
while a solve is live. Nothing in G2 is softened: the row still asks for a kill and a resume.

The proof is one command:

    bash tools/host/box/test_ckpt_resume.sh

It refuses to start while a solve looks live unless `--force` is given. It runs T0 (determinism),
then T1 -- SIGKILL mid-flight, resume, compare the dumped arrays with an uninterrupted run's -- then
the corruption and finished-run cases. Tens of minutes, not seconds. Its output, with the kill
timestamp, is the artefact G2 wants.

Two facts keep this honest: the test exists but has never been executed anywhere, and a green unit
test on the storage layer is not evidence that a resumed run is the same run. Section 5 stays the
specification, section 1 stays in force until T1 is recorded, and section 8's "no checkpoint code
exists" is now out of date -- this section is the correction. Flags, exit codes and the limits of
the evidence: `docs/CHECKPOINT_RESUME.md`.

---

## 4. The pilot

A deliberately truncated run at the exact production config: a few hundred steps, not the full
count. Same `--n-sub`, same `nx x ny x nz`, same `h`, same `dt`, same guard code path, same
steps-per-print (the solver prints every 25 steps), same launcher wrapper, same output shape. Not
a smoke mesh: a mesh that runs in a minute says nothing about 5.5 million cells.

Its job is four measurements and one end-to-end exercise:

1. Real s/step, from the solver's own progress lines (elapsed delta over step delta), never from
   the heartbeat field (section 7).
2. Real peak memory (`VmHWM`), not rss at an arbitrary instant.
3. Checkpoint write cost in seconds and bytes, once the checkpoint exists: the number that sets
   the interval.
4. The observed print period, which is what `STALL_eff` is derived from.
5. Dump, rename and reduce exercised end to end: the pilot must produce a `.npz`, get it renamed
   to a clean name, and print a non-empty TEM line. "The reduce line printed nothing" must be
   discovered in 20 minutes, not 13 hours. Not hypothetical: no line has ever been printed by
   this reducer for n_sub 12, because both attempts died before a dump existed.

**Pilot throughput is a LOWER BOUND on the long run's cost, never an equality.** The machine
slows as it heats: per 25-step interval cost in Run 3 swung 118 s to 235 s (4.72 to 9.40 s/step,
2.0x) while cpu/wall stayed pinned at 4.5 cores, so nothing there looks like contention and a
short cool pilot measures the fast end of the band. Quote the long-run estimate as a range with
that swing, and treat the top of the range as the number the watchdog and the operator's patience
must survive. Memory too: Run 3 held 5787 MB at 5,575,680 cells, about 1.09 KB/cell, so
estimates built on 0.93 KB/cell are floors.

---

## 5. Checkpoint and resume: the spec that makes sections 1-4 real

Resume is not a feature request beside the policy; it is the policy's enforcement mechanism.
Until T1 passes, section 1 forbids long runs.

**5.1 What must be saved.**

- Step counter `i` and the phase derived from it (warm / guard / accumulate), stored explicitly
  rather than re-derived on load.
- All six field components over the full grid, boundary-adjacent cells included: 6 x 5,575,680 x
  8 B = 267.6 MB uncompressed (arithmetic, not a measurement; measure bytes and write time in
  the pilot).
- The accumulation planes and their counts: per-station complex accumulators and `n_acc`. A
  missing or zeroed accumulator is a silently different experiment.
- Ramp/guard phase state: source amplitude and phase at step `i`, or the ramp table index plus
  its inputs. The guard turns on at a specific step index; a resume that re-derives it wrongly,
  or restarts the ramp at `i`, changes the experiment with no visible symptom until the end.
- The invariants, beside the arrays: `n_sub`, `nx`, `ny`, `nz`, `h`, `dt`, guard steps, total
  steps, `f0`, estimator settings, and the code version (commit id, or a hash of the solver file
  when git is absent).

**5.2 Atomic write.** Write `<path>.tmp` in the same directory, `fsync`, then `rename` into
place, keeping `<path>.prev` as the previous generation. Never write in place and never truncate
the good file first: a kill during a checkpoint must cost one interval, not the run.

**5.3 Interval.** Fixed in steps, chosen from the pilot's measured write cost so the write is a
small fraction of the interval (target under 2 % of interval wall time). State it in the brief in
both steps and seconds, and state the worst-case loss in seconds: that is the answer to "how much
work are we willing to lose", and it is the only defensible answer.

**5.4 Resume must re-verify, and refuse.** Compare every stored invariant against the current
invocation, print the comparison as a table, and on any mismatch refuse to start with a non-zero
exit and a one-line reason. Silently continuing with a different experiment is the worst
available outcome, because the output is well formed.

**5.5 Acceptance tests.**

- **T0, prerequisite: determinism.** Run the same short config twice uninterrupted and compare
  dumps. If they are not identical, byte-identity is not available as a criterion, and that has
  to be established and written down before T1 means anything; the threaded accumulators are the
  suspect (cpu/wall has been 4.5 cores throughout).
- **T1, the only test that proves the feature.** `kill -9` a short run mid-flight, resume it, and
  the final dump must be byte-identical to an uninterrupted run of the same config. Record both
  hashes, the kill time and the resume command in one file.
- **T2, corruption.** Truncate or corrupt the checkpoint: the solver must refuse to start with a
  clear message, not crash, and not "repair" the file.
- **T3, experiment drift.** Resume across a changed `--n-guard` and it must refuse. Repeat per
  invariant (`n_sub`, cell count, `dt`), because each is a different way to measure something
  else while looking healthy.

Anything weaker than T1 proves only that the code runs. A unit test that round-trips an array is
not evidence that a resumed run is the same run.

---

## 6. Death protocol

In this order. Do not reorder: step 2 is destructive, which is why step 1 comes first.

1. **Do not relaunch.** Nothing runs until the cause is written down.
2. **Copy the evidence out of the run directory first.** `temp/box_width/dispersion/` is
   volatile: the reduce file is truncated at every launch (`: >"$RED"`, `dispersion_nsub12.sh:942`),
   the solver log holds only the current invocation, and a relaunch reuses the same `.part.npz`
   staging name. Copy `run.log`, the solver log, the reduce file and any `.part.npz` into
   `evidence/<attempt>-<timestamp>/`. `run.log` is appended by `--tee`, which is why it still
   holds Run 2's preamble and `[abort]` at lines 32-96 beside Run 3's at 144-1000; rely on that
   for nothing else.
3. **Capture the kill reason** into the same directory as text files: the launcher's own
   `[died]`/`[abort]`/`[stall]` and final `STATUS` lines; the kernel ring buffer over the launch
   window (`dmesg -T`, or `journalctl -k --since <launch>`) grepped for `Out of memory`,
   `Killed process`, `oom`, `oomd`; `journalctl -u systemd-oomd` over the same window; the
   CPU-time series parsed out of the `[hb]` lines (step, cpu s, rss MB, step-silent,
   cpu-silent, STALL_eff) as a table, because a kill after a long plateau is a different story
   from a kill at a spike; and `MemAvailable` plus the launcher's kill ceiling as printed in the
   preamble.
4. **Write the cause down** (dated note beside the evidence, and the defect register if it is
   ours): launcher watchdog, launcher memory ceiling, kernel OOM killer, systemd-oomd,
   operator/session teardown, or UNKNOWN with the checks that ruled each candidate in or out.
5. **Only then** consider relaunching, and only if section 3 is satisfiable. Skipping step 4
   guarantees the same failure is paid for twice.

---

## 7. The two-log fact

**`run.log` contains the launcher preamble and `[hb]` heartbeats ONLY. The step/eta progress
lines exist ONLY in the solver log** (`temp/box_width/dispersion/dispersion_nsub12_solve.log`).
Heartbeats mean ALIVE. Step count means PROGRESS. Watching the launcher log alone tells you the
process exists, not that it is advancing.

Two traps in the heartbeat line, both of which have already caused misreadings:

- The field printed as `s/step` is **seconds per 25-step print interval**, mislabelled. Divide by
  25. Worked check, last two progress lines of Run 3: step 10050 at elapsed 47752.7 s and step
  10075 at 47890.1 s, a delta of 137.4 s for 25 steps, i.e. 5.50 s/step, while the heartbeat
  printed `143.62 s/step`. Read as 143 s/step, a 13-hour run looks like a 34-hour run.
- `STALL_eff` is derived live, `max(300 s floor, 3 x the longest recent print period x 1.5)`, and
  printed on the line it governs. A falling step count with rising `STALL_eff` and
  `cpu-silent 0` is a slowed machine, not a wedged process: Run 3 held 4.5 cores at
  `cpu-silent 0 s` for hours while per-interval cost swung 2.0x.

---

## 8. What this document does not claim

- **Checkpointing does not prevent kills, it prices them.** The kill that ended Run 3 would still
  have ended it under section 5; the difference is 13 h 18 m becoming seconds to one interval.
- **The Run 3 killer is UNKNOWN.** Candidates: kernel OOM killer, systemd-oomd, operator session
  teardown. That investigation is outstanding and is step 3 of section 6. Two facts argue against
  the launcher's own memory ceiling (it printed "the LAUNCHER did not kill it", and rss sat at
  5787 MB against a 6902 MB ceiling), but they do not identify the cause. This policy is not a
  fix for it.
- **The h/2 question is still open.** No number came out of either attempt, and the
  pre-registered verdict rule in `docs/report/TE_PREREG_NSUB12_20261201.md` is unspent. Nothing
  here moves R1, R2 or R3.
- **No static wall-time estimate is trustworthy on this machine.** The preamble said 30825 s, the
  run took 47906 s. Hence section 4, and hence ranges rather than points.
- **Section 5 is a specification, not a description.** No checkpoint code exists. The headline
  rule is therefore in force and long runs remain forbidden until T1 is recorded.

---

## 9. Provenance

Read, not modified: `temp/box_width/dispersion/run.log` (Run 2 preamble and `[abort]` at 32-96,
launch pid at 210, watchdog and memory ceiling at 92 and 41, Run 3 `[died]` at 998-1000),
`temp/box_width/dispersion/dispersion_nsub12_solve.log` (progress to step 10075, elapsed
47890.1 s, eta 594 s), `tools/host/box/dispersion_nsub12.sh` (938 resume message, 942 reduce
truncation, adaptive `STALL_eff`, `PROGRESS_EVERY` default 60 s at 345),
`tools/host/box/boxstudy.py` (no checkpoint or resume path; `.npz` written at the end only),
`docs/report/TE_PREREG_NSUB12_20261201.md` (unspent verdict rule).
