---
# Pre-registration amendment v3: pulse-reflection ESTIMATOR (A1-A5)

**Frozen, still PRE-DATA.** Nothing about the experiment changes: same two arms,
mesh, four stations, decision order and thresholds. Only the ARITHMETIC of v2
section 8 is amended, before any pulse record exists -- chunk 2 of `run_pulse.py`
imports no solver, writes no file, and every solve flag refuses with status 2.
v2 said, in section 14:

    Frozen. Amendments require a new file, not an edit.

so v1 and v2 are untouched, byte for byte, and this is the file that clause asks
for; where v3 is silent, v2 remains binding, clause for clause. STATUS: no pulse
record, either arm; no solve run (`--arm pml` exits 2); every number below is
closed form from s3/s4/s6 and `ricker_ref()`, no data; `--selftest` = 30 + 25
checks, 0 failed.

## A1 -- s8 steps 2-3: the +/-280 PEAK SEARCH is withdrawn

v2 said:

    2. n_inc = round(predicted incident arrival); search [n_inc - 268, n_inc + 268] for
       max abs(v) -> p_inc.
    3. n_ref = round(predicted reflection for THAT arm); search [n_ref - 280, n_ref + 280]
       for max abs(v) -> p_ref.

why (derived, not chosen): the window is centred on the PREDICTED arrival and no
search runs. s6's prediction is good to 0.0695 steps (self-test (a), worst frozen
deviation, cell 200) while the declared half-width is 280 -- 4000x that error -- so
a search can only move the window AWAY from the packet centre, and in a window
holding no packet (the point of A2) it returns the maximum of noise. Hence
`p_inc = round(t_inc)`, `p_ref = round(t_ref)` from s6, and the +/-268 window is
exactly s8 step 4's. SEARCH_HALF (280) survives ONLY as the A2 guard: a declared
tolerance, not a search. Self-test (6) prints worst |t_true - centre| = 0.289
steps.

## A2 -- s8 step 8: the midpoint quiet-gap floor is WITHDRAWN

v2 said:

    8. Quiet-gap floor: peak-to-peak in the +/-268 window midway between the arrivals, in dB
       relative to A_inc. A -30 dB (0.0316) measurement requires that floor to be below
       0.0316 * A_inc; the floor is printed and GATES measurability, not physics.

why (derived, not chosen): that window clears both packets only if their
separation is >= 4 * amp_half() = 1072 steps. s6's are 1466.61, 1318.54, 1107.01
and 824.97, so CELL 200's window straddles both packets and returns the wavelet's
own -0.446041 side lobe, 0.297 of A_inc_pp: a floor that is quiet at three stations
and a side-lobe measurement at the fourth gates nothing, and retuning its width
would be a search inside the property being measured. The floors are instead
DERIVED from s4 and s6 alone, outside EVERY packet support of BOTH arms:

    support_half  = 268.4720 steps   (s4: |a| = 2.5 support edge, 268.471992)
    guard         = 280 steps        (s8's declared arrival tolerance, reused)
    PRE  = [0, floor(t_inc_min - 268.4720 - 280)]        = [0, 145]      (146 samples)
    POST = [ceil(t_ref_max + 268.4720 + 280), 3199]      = [2731, 3199]  (469 samples)

t_inc_min = 694.134 (cell 18) over the stations, t_ref_max = 2181.899 (cell 18,
PEC) over BOTH arms -- PEC is later by 21.153 steps (s7) -- so one pair serves both
records. Rounding is AWAY from the packets (floor PRE, ceil POST) so the guard can
only grow; exact edges 145.662 and 2730.371. An empty window raises ValueError
rather than reporting a floor over no samples (self-test (7)). On the
reflection-free synthetic record PRE worst 1.56e-10 and POST worst 4.46e-109 of
A_inc_pp -- 166 dB and 2137 dB below R1 -- clearing the nearest support edge by
280.662 and 280.629 steps (self-test (8a)).

## A3 -- new: the incident packet's own leak into the reflected window

v2 said: nothing. Section 8 has no term for the incident packet's tail inside the
reflected window; s8 step 8's midpoint floor was the only thing expected to cover
it.

why (derived, not chosen): the reflected window opens at t_ref - 268.472 = 556
steps after the incident peak at cell 200 -- t_ref itself is 825 steps after that
peak, and the incident support ends 268 steps after it, so only 288 steps of clear
space separate the incident support edge from the reflected window edge -- and
`ricker_ref()` is truncated nowhere, so the incident tail sits inside it and
floors it however quiet the field is. That leak is closed form -- peak-to-peak of
`ricker_ref()` over the reflected window, over A_inc_pp -- so it needs no data.
Analytic cross_leak, rel. A_inc_pp:

    cells 18/60/120/200   pml 1.28e-52 / 3.43e-40 / 2.57e-25 / 7.53e-11
                          pec 1.62e-54 / 7.48e-42 / 1.22e-26 / 1.03e-11
                          worst 7.53e-11 = -202.5 dB (cell 200, pml)

172.5 dB below R1 = 0.0316 (self-test (8b)). Not a safety margin: on a
reflection-free record the MEASURED |Gamma| at cell 200 is 7.53e-11, the analytic
value to three digits (self-test (4)), so a -60 dB reflection is resolvable by 8.5
orders of magnitude.

## A4 -- s8 step 8's "GATES measurability" made arithmetic

v2 said:

    8. ... the floor is printed and GATES measurability, not physics.

why (derived, not chosen): after A2 the printed floors are ~1e-10, so a gate on
them alone passes everywhere and gates nothing. What limits a station is
max(floor_pre, floor_post, cross_leak) = `resolution`, so R1 may be claimed only
where `gamma + resolution < 0.0316` -- s9's own threshold, used twice, NO new
constant. A failing station is `floor_limited` and its |Gamma| is an UPPER BOUND,
never a measurement; the aggregate carries `r1_stations_clean` and an R1 claim
needs >= 3, matching s9's "3 or more stations" -- this can only make R1 harder.

## A5 -- s8 step 7: raw windows, reported, never gating (clarification)

v2 said:

    7. Energy ratio sqrt(sum v^2 over ref window / sum v^2 over inc window) is reported
       beside |Gamma| and must agree within a factor 1.25, else the station is reported as
       suspect.

why (derived, not chosen): step 7 is written as sum v^2 over the windows, so it is
applied to the RAW segments, while |Gamma| (max-min) and the sign (mean-removed
dot) are DC-immune. With a DC offset of 1e3 x A_inc it reads 0.1000 -> 1.0000 at
station 18 and flags all four suspect while |Gamma| moves by 2.65e-13 (self-test
(5)), so it is REPORTED beside |Gamma| and never gates: a DC-offset record has not
failed the measurement. No solve has produced such an offset.

## What this file does NOT change

R1 = |Gamma| < 0.0316 at 3+ stations (s9); the control gate, sign -1 in [0.80,
1.25] at 3+ stations (s9 step 0); the -60 dB point prediction (s10); the arms of
s7, the times of s6, the four stations, the decision order. No threshold moved, no
station added or dropped, no v1/v2 number edited. Reproduce all of it with no
solve: `run_pulse.py --selftest` (exit 0).
