UNVALIDATED - visual exploration only. S-parameters are not yet quotable until C12 closes and C9 passes. These fields are correct as computed by the solver; the numbers extracted from them are not yet certified.

# Waves exploration - unvalidated renders of ONE field dump

**UNVALIDATED - visual exploration only. S-parameters are not yet quotable until C12 closes and C9 passes. These fields are correct as computed by the solver; the numbers extracted from them are not yet certified.**

The line above is the banner burned into the footer of every image in this directory.
It is reproduced verbatim as the first line of this file on purpose.

## What these images are, and what they are NOT

These are **renders**. Nothing more. They were produced by
`scripts/render_waves_exploration.py`, which reads one already-existing
`emfit.vis/2` field dump and draws it. No solver was run to make them, nothing was
fitted, no mask was loaded and no S-parameter was extracted.

They are **NOT** a physics result. They are **NOT** quotable. They are **NOT**
validated. **They do not demonstrate that the solver is correct.** The fields drawn
are the fields the solver dumped; nothing in this directory re-derives, checks or
certifies them. A picture that looks like a wave is a plausibility check of the
*rendering*, not evidence about the *solver*.

## Source dump

| item | value |
|---|---|
| path | `artifacts/reference_sim_volume.npz` |
| bytes | 40,407,762 |
| sha256 | `ad7fb3692b905e6519c194e498c1e4b5ee10f21ff43c66144d7aad9b613ce7e4` |
| schema | `emfit.vis/2` |
| created_utc | 2026-11-16T13:20:03+00:00 |
| engine | `emfit.fdtd.fit-leapfrog/microstrip_wave` |

Members used: `ez_ycut` (2400 frames x 62 x 22 float32), `frame_index`, `t_ns`,
`ez_xcut_near` (240 x 212 x 22), `frame_index_xcut`, `x_mm`, `y_mm`, `z_mm`,
`cell_m`, `dt_s`, `nt`, `nsteps`, `j_cut`, `port_x_mm`, `load_x_mm`, `load_ohm`,
`xcut_near_mm`, `xcut_far_mm`.

Geometry: nx=62, ny=212, nz=22, cell 0.4 mm, dt 0.76263 ps, nt=nsteps=2400,
j_cut=106 (y=42.4 mm), port x=3.2 mm (cell 8), load x=20.0 mm (cell 50, 50 ohm).
`x_mm` has 62 samples spanning 0-24.4 mm; `z_mm` has 22 samples spanning
0-8.4 mm; `y_mm` has 212 samples spanning 0-84.4 mm.

## Axes and extents of the shipped images

The dump stores both planes with the propagation/transverse axis FIRST, so the
drawing code transposes (`.T`) to put the sampled axis on the horizontal and
`z` on the vertical. As shipped:

* **y-cut images** (`ez_ycut_propagation.gif`
  and all five stills): horizontal axis = **x [mm] along the line, 0-24.4 mm**
  (62 samples at 0.4 mm); vertical axis = **z [mm] grid normal, 0-8.4 mm**
  (22 samples). `origin="lower"`, so **z = 0 is at the bottom** of the panel.
  The **port (3.2 mm) and load (20.0 mm) are marked on the horizontal axis** as
  vertical lines, which is where those planes physically are.
* **x-cut image** (`ez_xcut_near_x20.4mm.gif`): horizontal axis = **y [mm]
  transverse**, over the crop window **36.4-48.4 mm** (the strip centre at
  y = 42.4 mm, index 106 of the 212-sample y axis, plus/minus 6.0 mm); the drawn
  extent runs across the **30 y samples inside that window, i.e. 36.4-48.0 mm**
  (0.4 mm per sample, out of the dump's full y axis 0-84.4 mm). Vertical axis =
  **z [mm] grid normal, 0-8.4 mm**, `origin="lower"`. The crop window and the
  strip centre are printed in that axis label, so the cropped span is stated in
  the image itself.
* Panel aspect is not stretched: the y-cut axes panel measures 961x331 px, and
  961/331 = 2.90, which is the physical extent ratio 24.4/8.4 = 2.90.

## Regeneration

```
python3 scripts/render_waves_exploration.py --npz artifacts/reference_sim_volume.npz --outdir artifacts/waves_exploration
```

The producing script's own defaults are `--ycut-lo 1 --ycut-hi 720 --ycut-stride 8
--ycut-fps 15` and `--xcut-lo 1 --xcut-hi 720 --xcut-stride 20 --xcut-fps 12`,
i.e. steps 1,9,...,713 (90 frames) and steps 1,21,...,701 (36 frames). The
delivered frame counts match those defaults exactly, and the step lists are
recorded per output in `MANIFEST.json`.

## Measured products

Bytes and sha256 read back from the shipped files; both agree with `MANIFEST.json`
in this directory.

| file | bytes | sha256 | dims | frames |
|---|---|---|---|---|
| `ez_ycut_propagation.gif` | 846218 | `16a5044ce3eb9fd714e0df48ca37c30048791959dd9605dc3d6e953e567b434f` | 1600x540 | 90 |
| `ez_xcut_near_x20.4mm.gif` | 235381 | `1529e19b1a13a02843b9f62e5d6fd882840c76284cf3c7c99bac7095b5b71008` | 1600x540 | 36 |
| `ez_ycut_still_step0151.png` | 81493 | `1b496e0f77f7609ac1222248f540cab2eff1c2d39d27e3f7af1a4b922f0c7738` | 1600x540 | 1 (still) |
| `ez_ycut_still_step0251.png` | 83330 | `f783b2994760dce0dbcf3aa8a189b7bb28101b15df435072967cbe9756f64945` | 1600x540 | 1 (still) |
| `ez_ycut_still_step0331.png` | 82498 | `1f8e652ddd15a509d32b29024b1cccc0efe216a4342da5d358bd9648939aec3a` | 1600x540 | 1 (still) |
| `ez_ycut_still_step0476.png` | 82331 | `0650a3096cc06abddf0009be36d3f3f716f8dcefec545bb5bf1a40e5c72e8788` | 1600x540 | 1 (still) |
| `ez_ycut_still_step1200.png` | 78755 | `a6cb4972c68c5178d69661cfd5be6a3514a66969b280b7c446c9bfddb5599eb0` | 1600x540 | 1 (still) |

GIF playback rate, measured from the embedded per-frame `duration`, is **not** the
requested fps: 15 fps requested -> 60 ms/frame stored -> 16.67 fps actual; 12 fps
requested -> 80 ms/frame stored -> 12.5 fps actual. GIF delays are quantised to
centiseconds, so the animation plays ~11 % faster (y-cut) and ~4 % faster (x-cut)
than the fps argument asks for. Frame counts are exact; the rate is approximate.

## Frames used, and why

The y-cut animation covers steps 1-720 every 8 steps: injection, first arrival at
the load and one reflection back to the port all fall inside that window. Steps
721-2400 were deliberately not animated. The step label in each frame states the
real denominator (`Step s / 2400`), so the truncation is visible in the image itself.
The x-cut animation uses the same window every 20 steps. The five stills are at
recorded steps 151, 251, 331, 476 and 1200.

## Banner: verified in the pixels

For each of the five PNGs, `PIL` reads the PNG `Description` text chunk and it
begins with the banner string verbatim (211 characters, followed by the two
provenance lines; chunk total 590 characters). For the GIFs the banner was
verified structurally instead, from the footer band (bottom 62 px of 540):

* Three clean, non-overlapping text lines occupy band rows **10-19** (the banner
  line), **33-42** and **50-58**; **identical segmentation in all seven files**.
* All band ink lies inside columns **10-1286 of 1600**, so nothing is clipped
  horizontally.
* The banner-line ink mask (band rows 10-19) is **identical across all seven
  files** - 2203 ink px, **0 differing px** - so the same banner text is burned
  into every product.
* `check_footer()` in the rendering script asserts that neither the banner nor
  the provenance lines run past the footer band.

## Determinism: measured

The script was run a second time into a **fresh temporary output directory** and
every product compared by bytes and sha256 against `MANIFEST.json`.
**All seven products are byte-identical** (both GIFs and all five PNGs, sizes and
hashes equal). Only `MANIFEST.json` itself differs (**6973 B** for the fresh run
vs **6987 B** for the shipped one), because its `regenerate` field embeds the
output directory path; the image bytes are unaffected.

## Corrections in this artefact

An earlier revision of these images was plotted with the **propagation axis on the
vertical**, so both axis labels were wrong and the pulse appeared to travel
vertically. That is fixed in the shipped images: the shipped renders put x on the
horizontal axis and z on the vertical, as described above.

It was caught **not by looking at the picture** - the transposed render looked
entirely plausible - **but by two measurements**:

1. **Geometry first.** `x_mm` has 62 samples and `z_mm` has 22, port and load are
   at x = 3.2 mm and 20.0 mm, and the `|Ez|` peak in the data advances along the
   **same array axis** that this port/load geometry says is x. In the shipped
   dump that walk is cell 8 -> 13 -> 30 and on to cell 50 (port cell -> load
   cell) from frame 159 through frames 255 and 319, back to cell 8 at frame 479,
   then out to cell 50 at frame 639. A render that draws that axis vertically is
   drawing the plane
   transposed, whatever its labels say.
2. **Aspect second.** The plotted panel's width/height ratio must equal the
   physical extent ratio of the plane it claims to show. For the y-cut panel that
   is 961/331 = 2.90 against 24.4/8.4 = 2.90; the transposed revision did not
   match, because it plotted the 22-sample z span across the 24.4 mm width.
   As a further, independent check, the field-strength marginal along the
   horizontal axis correlates with the data's own x-profile at r = +0.81 / +0.74
   / +0.84 / +0.65 for steps 151 / 251 / 331 / 476, while the swapped hypothesis
   gives inconsistent signs (-0.42, +0.66).

The check that caught it is recorded here on purpose: a wrong orientation is
exactly the kind of error a pretty image hides, and "the animation looks like a
wave" cannot distinguish x from z.

## Numeric sanity check of the animation (no display available)

Computed from `ez_ycut` along the propagation axis (axis 1 = x, 22 samples across,
62 along), over the dump's 2400 frames (the GIF draws 90 of them). `x_cell` is the
index of the maximum `|Ez|` along x; cell 8 = 3.2 mm = the **port**, cell 50 =
20.0 mm = the **load**.

```
frame   x_cell of max|Ez|   reading
  159          8             peak still at the port (injection ramp)
  255         13             outbound
  319         30             outbound, past mid-line
  479          8             peak back at the port (reflection returned)
  639         50             second outbound leg, peak at the load (20.0 mm)
```

Between the frame-319 sample and the frame-479 sample the peak reaches cell 50,
the load at 20.0 mm.

Read of the sequence: **consistent with a travelling pulse, and with a
reflection.** It is not flat and it is not noise: the maximum walks monotonically
from the port at cell 8 out to the load at cell 50, comes back to cell 8, and
leaves again. The motion is real; the shipped renders draw it along the
horizontal axis, which is x, as argued in the corrections section above.

## Known limitations of the source run

Read directly from `structures.json`:

* The entry naming **this** dump is `id: reference_sim`, `field_dump.path:
  artifacts/reference_sim_volume.npz`, `cells: 62x212x22`. Its `mismatch` field is
  **false** and its record is full length: `nt` = 2400 and `nsteps` = 2400 in the
  dump, so *this* dump is **not** the one flagged mismatch and is not partial.
* `mismatch: true` is recorded on a **different** entry: `id: build_A_50ohm`,
  field `mismatch`, status `field+sparams (mismatched runs)`, path
  `evidence/termination/build_A_50ohm_p51_ghostwave_fields.npz`. Its fields are
  **not** the fields rendered here.
* The "partial step count" limitation is also recorded against a different dump:
  `id: build_B_100ohm`, where the free-text field `field_dump.run` reads
  `B (n_line 54, 100 ohm load, 1500 of 2400 steps)`. Again not this dump. There is
  no numeric steps-captured field; the 1500-of-2400 statement exists only inside
  that prose string.
* `ez_xcut_near` is itself coarsely sampled: `frame_index_xcut` has 240 entries
  (stride 10) covering steps 1..2391, and its planes are drawn from that
  decimation.

## What a reader should be able to see

A compact pulse being launched at the port end, travelling along the strip
left-to-right, striking the load plane at 20.0 mm, partially reflecting and
running back to the port, then making a second round trip while the amplitude
decays. Seeing that is a **plausibility check of the rendering** - it shows the
renderer is drawing a sequence of fields that behave like a wave. It is **not** a
validation of the solver, not a measurement of anything, and not quotable. The
velocity, reflection coefficient and any S-parameter remain uncertified until C12
closes and C9 passes.
