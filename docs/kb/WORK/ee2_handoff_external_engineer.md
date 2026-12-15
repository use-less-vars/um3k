---
# EE 2 -> external engineer: UI and playback status

As of branch `ui/revive`, HEAD `a2af29f`. Written by EE 2 (UI strand). EE 1 owns the engine and the measurement layer; nothing here changes his code.

## 1. What the app is

- `server/poc_app.py` (~22k lines): one Trame + Vuetify3 app. The 3-D view is pyvista/VTK rendered ON THE HOST and streamed to the browser by trame-vtk as one JPEG per frame over a websocket (`view_handle.update()`). No server-side GPU path, no WebGL, no video codec.
- The operator starts it in the foreground: `PYTHONPATH=. python3 server/poc_app.py` -> http://127.0.0.1:8080/ (Ctrl-C to stop). Solves are started by hand by the operator on the host, outside this process.

## 2. The play pipeline (measured on the operator's box)

- One beat per period (12 fps default = 83.333 ms; 24 fps = 41.667 ms was the old default, measured as over-subscribed - the Run 2 numbers below are at 24 fps): `_show` -> `_tick_render_and_push` -> `_push_still` -> `_push_still_now` -> `view_handle.update()`. That last call is the ONLY trame call; there is no local `plotter.render()` (render_ms 0.000).
- Run 2, 2700 ticks: total 23.05 ms per beat, push 18.84 ms, interval 41.732 ms vs period 41.667, mean slip 1.24 ms, p95 2.03 ms. push_ms histogram is unimodal, 81 % of beats in 15-25 ms.
- View quality pair (JPEG quality, render-window ratio): default 100 / 1.00. The cheap pair 30 / 0.50 measured push 13.90 vs 23.35 ms, i.e. ~10 ms, all of it in the push. The RATIO is the lever; quality 70 vs 100 is free.
- trame-vtk facts read from the installed source (`trame_vtk/.../publish_image_delivery.py`): `push_render` returns before `still_render` while a view is animating (:33-50), so a discarded still is FREE; `animate()` pushes the animated view at adaptive 30 fps with a floor of 12; `set_view_quality` renders nothing; the stale path retries every 0.5 s ten times and then gives up. No debounce or coalescing anywhere.
- Three gates can hold a beat: the scrub hold, the paint cap, and a deliberate 'hand on the view' hold (the operator's decision: while he zooms or orbits, playback waits and resumes from the same position).

## 3. The open complaint

Operator, freshly booted machine, no solve, nothing else running: the frames are still 'ruckelig' (jittery) in Chrome, a little worse in Firefox. It is 'fine for now' but he wants a stable, non-jittery simulation.

- RULED OUT: the play clock. See the slip numbers above - ticks fire on time.
- NOT MEASURED: any browser-side frame timestamp. So the evidence is the operator's eye plus even server intervals; there is no per-frame number from push to on-screen pixel.
- Candidates, in the order I would check them: (a) the pipeline is over-subscribed at 24 fps - 19 ms of work inside a 41 ms period leaves no room for the browser's decode and texture upload; (b) a full JPEG decode plus texture upload per beat; (c) trame's own animated view push repainting the last delivered image at an uneven cadence while the operator's hand is on the view; (d) Firefox slower than Chrome at the same workload.
- The cheap discrimination, two minutes each for the operator: `--fps 15` (same work, bigger period) and separately `--play-quality 30 --play-ratio 0.50` (~10 ms off the push). If 15 fps is steady, the pipeline is over-subscribed and the fix is a slower, steadier beat - not a rewrite.

## 4. The question for the external engineer

Is Trame the wrong framework for this? My honest reading: it is an image streamer, so every frame costs a host render + encode + websocket + browser decode, and a Rust or C++ rewrite would keep all four. A genuinely stable sim would need a different transport (server-side GPU plus a video codec, or push numpy and draw in WebGL). Real, but a project rather than a patch. Would you invest there, or hold the line at 'slower and steadier'?

## 5. The colour defect (separate and visible)

The plane cross-section draws |Ez| LINEAR with a fixed clim 0 .. 0.64246 (rule: one value for the whole run, the median of each frame's p99.5). Because the values bunch near the top, most cells land in the red end and the operator sees 'red everywhere in the beginning'; the structure vanishes. The volume layer already uses a 60 dB log range `(peak*1e-3, peak)`. That 250x gap between the two layers is an open design item (R3, 'one range one bar') and needs a decision: (a) the plane gets the same 60 dB log as the volume - one range, one bar, consistent, my recommendation; (b) the plane stays linear with a lower data-driven max; (c) per-frame auto range - rejected, it flickers. If the dump can carry a per-frame p50/p99, both layers can pick their range from data instead of a constant.

## 6. Constraints I work under

- R1 one playhead. R2 evaluate at the playhead. R3 one range one bar. R4 no translucent volume by default. R5 decouple play from paint.
- Never blank a picture to make a point. Never print a claim the code cannot support - comments and log lines count.
- Tests green on this branch: 227 (17/27/46/97/40). One pre-existing failure elsewhere, not ours: `tests/test_c9_far_window.py::test_derivation_gives_cells_18_to_423_in_every_box[k12nc60]`.
- Still open on the UI side, awaiting the engine/volume work: `server/um3k_context.py:159` (`stations<=1`) reaching `poc_app.py:16291`; the ungated `add_volume` around :11008; the view controls that only appear when `info["e_abs_volume"]` (early return ~:20575); and a real Quit button (the operator Ctrl-Cs the foreground process).
- RESOLVED since that note - those three are NOT orphans as of HEAD: `toggle_view` is DELETED (zero occurrences in `server/*.py` or `tests/*.py`); its live replacement is the VBtn "Switch plane" (`server/um3k_panels.py:309-312` -> `ctrl.mode_toggle` -> `server/poc_app.py:19216-19217`). `structure` is REPLACED by the live `solve_structure` picker (`server/poc_app.py:20155-20183`: VSelect, label "Structure", real handler writing `state.structure_readout` at :17340); the bare string survives only as a boot-JSON document key (`server/poc_app.py:9600`, pinned by `tests/test_poc_state.py:561-563`). `station` is a deliberate INERT STATE KEY - no widget, no `@state.change` listener - set at boot (`server/poc_app.py:17520` `state.station = n_st // 2`), read at :17526 and :12838, re-written at :16036, feeding only the readout (`tests/test_control_dispatch.py:37-40` states the shipped page has no station slider and registers no listener; :410 asserts it).
---


---

## Two asks from the UI side (A4 / A5) - engine data, not UI work

Until these land the UI does not build the stub demo or the mode viewer: both are waiting on a datum that does not exist yet, and the UI invents neither geometry nor a contract.

- **A4 - one canonical shunt open-stub dataset.** The UI cannot show a distributed stub because none exists: `demo_microstrip_stub` with `load_kind=open` is an interim LUMPED load (a single shunt capacitance), so the page must label it "lumped load, not a distributed stub". Asked for: ONE canonical shunt open-stub case - real distributed stub geometry (stub length/width, ports placed), a magnitude sweep across the bandstop notch in |S21|, demo-labelled, in the studies registry. Until it exists the UI does not invent geometry.
- **A5 - port-mode data contract.** A 2D transverse mode shape per port and per frequency, as an artefact the UI can read, so the mode viewer can be written against a real contract rather than guessed.
- **A3 (console side, follow-up):** the Study Console (`server/study_console.py`, commit `1c0c151`) mints `claim: RECORD_ONLY` for study output because `emfit/studies.py` carries no claim field today; when A3 (claim vocabulary in every result record) lands, the console should READ the study's claim instead, so the console does not become a second mint.
