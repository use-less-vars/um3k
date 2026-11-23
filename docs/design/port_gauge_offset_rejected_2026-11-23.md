# Port-plane gauge offset: REJECTED, do not re-apply

**The patch described in section 1 was implemented, measured and reverted, and
it must not be re-applied** -- no integer-column move of the port pair fixes the
arm disagreement, because the disagreement is not an offset.

Date: 2026-11-23.  Status: rejected, reverted, working tree clean.  Builds on
`docs/design/spatial_collocation_audit_2026-11-04.md` (section 7, line 57).

## 0. The claim in one paragraph

The 22.77 % disagreement between the sheet and lumped arms on |S21| is not a
port-gauge offset.  It is the sheet source's own near field corrupting the one
column the port pair `v_port` / `i_trunc` is read on.  A whole-cell move of that
read relocates the misalignment instead of removing it: it changes which
contaminated column is quoted, and nothing else.  The candidate that minimised
the disagreement therefore minimised it by selection on the outcome.

## 1. (a) The rejected candidate, and what it measured

Move BOTH `v_port` and `i_trunc` to node column `ix_port + 1` (single-face
current, no interpolation), with `x_port = (ix_port + 1) * cell`.
Measured: the two arms agree to **1.146 %**, down from **22.77 %**.  Implemented,
measured, reverted; the working tree is clean, no trace of the candidate is in
the tree, and nothing below is a hint to retry it.

## 2. (b) The k-table: there is no plateau (|s21|, loaded)

```
sheet   single-face   k=0 1.1719430   k=1 0.9395679   k=2 0.9341483
lumped  single-face   k=0 0.9545873   k=1 0.9503309   k=2 0.9474437
sheet   node-avg      k=0 1.4854690   k=1 0.9438271   k=2 0.9389510
lumped  node-avg      k=0 1.2654819   k=1 0.9554433   k=2 0.9518132
sheet   split1.0 single-face  k=0 0.9463313  k=1 0.9396163  k=2 0.9338897
```

Agreement between the arms is 1.146 % at k=1 but **1.423 %** at k=2.  k=1 is the
minimum of two curves that are both still drifting, not a convergence, and |s21|
still moves 0.55-0.6 % per cell.  A quantity that has not converged cannot be
used to select the offset that makes the arms agree.

The load-free `-V/I` (ohm) says the same, one offset at a time:

```
sheet    k=0 28.7187+1.6237j   k=1 53.0750+5.2330j   k=4 51.6802+5.0164j   k=10 50.6890+4.7625j
lumped   k=0 53.6261+20.9214j  k=1 52.6187+17.3513j  k=4 51.0604+10.8380j  k=10 50.5517+6.0068j
station fit  51.57625884085035+3.812693640757752j (sheet)
station fit  51.94466844779731+4.021044142394133j (lumped)
```

At k=10 the sheet ratio is still **0.89 ohm low** and **25 % high in its
imaginary part**.  No offset converges, so choosing the one that minimises the
disagreement metric is selection on the outcome.

## 3. (c) The half-cell reason an INTEGER-cell move cannot be the fix

On the 119x60x33 large configuration (cell = 0.26666666666666666 mm, the one mesh
carrying every number here), `plate_current(k)` is centred at `(k + 0.5) * cell`,
while the voltage at column k sits at `k * cell`.  With beta = 230.260152684443 rad/m (sheet, load-free fit),
the pair is `beta * cell / 2` = 230.260152684443 * 2.6666666666666666e-4 / 2 =
0.030702 rad = 1.759 degrees apart **at every k**.  Moving both by one cell
relocates the misalignment; it never removes it.  The half-cell geometry, and so
the invariance in k, is what matters.  On the 62x44x22 study mesh (cell = 0.4 mm,
beta_two = 232.79891853803187 rad/m) the same quantity is 0.046560 rad = 2.668
degrees: the defect is mesh-dependent in phase, but it is never zero.

This is already documented, for the same port-plane pair, at
`docs/design/spatial_collocation_audit_2026-11-04.md:57`: `v_port` is
`port.voltage(e)` at `x = ix_port * cell` against `i_trunc = plate_current(h,
cc, ix_port, ...)` at `x = (ix_port + 0.5) * cell`, "+0.5 cell = +0.2 mm
downstream, uncompensated".  Nothing here re-derives it.

## 4. (d) The k=0 finding that DOES stand

The source column sits inside the source's own near field, catastrophically so
in the sheet arm: **28.7187+1.6237j** against the
**51.57625884085035+3.812693640757752j** station-fit line is a factor **1.795**
off, and the very NEXT cell reads **53.0750+5.2330j**, a **1.848** jump in ONE
cell.  The lumped arm is corrupted too, mildly: **53.6261+20.9214j**, i.e. 20.9
ohm spuriously reactive.  Sheet k=0 also fails the passivity bound outright, at
**1.4561165883785823**.

So the 22.77 % arm gap is dominated by the sheet source's near field corrupting
the port column, NOT by which integer offset is chosen.  Any single-column V/I
read at the source plane is unusable in both arms; that is the finding worth
keeping.

## 5. (e) Why the station fit is NOT the replacement

Fitting a forward plus backward wave over the clean stations (residuals
0.8-3.9 %, backward/forward 0.003329 sheet and 0.003846 lumped) and
back-propagating to the port gives an arm-DEPENDENT transfer: **0.7665015210**
(sheet) against **1.0031750094** (lumped).  That is a **31 %** spread, and it
moves the arms in OPPOSITE directions, so it normalises nothing.  A second,
independent objection: the load-free window carries |B/A| 0.0033 while the
loaded port carries |gamma| 0.2875173078100047, so a load-free window cannot
validate a loaded port read in the first place.

## 6. (f) A lemma worth keeping

Given a FIXED V/I pair, moving the reference plane `x_port` changes only the
PHASE of s21, never its magnitude: `ports.fit_station_impedance` defaults to
`alpha = 0`, and `line_s21` de-embeds on the same beta.

This says NOTHING about moving the GAUGE COLUMN k.  A different column is a
different V/I pair, so |s21| moves materially -- 1.1719430 -> 0.9341483 over two
cells, the k-table in section 2.  Read the lemma as "with the pair held fixed,
the reference plane is a phase-only question", and never as "any reference-plane
debate is harmless".

## 7. (g) The mechanism, so nobody searches again

`a_port = forward_wave_amplitude([v_port], [-i_trunc], [x_port], ...)` at
`studies.py` ~4279 is built from the RAW single-column pair, so it is the only
thing the offset touches.  `a_cut` (~4281) is invariant: |a_cut| =
**15888.506779770658** (sheet) and **875637.4462090287** (lumped) in every
variant.  `raw_s21 = a_cut / a_port` (~4296).  `z0` reaches only gamma/s11,
gamma_port and the passivity sum (~4350) -- nowhere near either amplitude.

Consequence: **PASSIVITY IS NOT AN INDEPENDENT CHECK on the offset.**  A change
that moves `a_port` and leaves `z0` alone cannot be adjudicated by the passivity
sum, and a passivity verdict quoted in favour of one offset is circular.

## 8. (h) What a real fix looks like

Two separate pieces of work, neither a 3-line change:

1. Take `a_port` from a modal projection of the port-plane fields onto
   `PlaneMode`, not from a per-column V/I ratio.  The machinery already exists:
   `emfit/modal.py`, and `build_mode_plane` inside `microstrip_wave`.
2. Guard the port plane against being read inside the source's support, so the
   read is refused rather than quietly taken in the near field (section 4).

Until (1) exists, the honest reading is "measured on column `ix_port`, half a
cell misaligned, inside the source near field": no integer offset improves it.
