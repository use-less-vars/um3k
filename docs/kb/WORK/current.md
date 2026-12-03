---
status: current
layer: work
pinned_commit: 956b854bc03d77ae92f47b9f38c7d5369c2affed
pinned_at: 2026-12-03
byte_budget: 10240
last_verified: 2026-12-03
reads_when: when picking up the termination work in flight, or asking what is open before dispatching the next arm
supersedes: null
superseded_by: null
---

# Current Work — The Cockpit and the Toolkit

**The Vision:** The UM3K is a sandboxed physics engine. It provides a safe, verifiable boundary (no subprocesses, no host escape) that an external agent or a human can drive. The machine is the solver, the UI, and the artifacts. It is *not* an agent.

**Immediate Goal:** Connect the solver's capabilities to a UI the user can drive. Start with test structures (stub notch, quarter-wave transformer), add a KiCad import path, and build a live-update mechanism so changes to `structures.json` appear in the UI without a restart.

**Current Phase:** Phase B — The Stub Notch.
