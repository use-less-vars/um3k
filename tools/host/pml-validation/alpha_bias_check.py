#!/usr/bin/env python3
"""alpha_bias_check -- is the drive-on station-phasor alpha a windowing artefact?
E(x,t) = A(t-x/vp)*carrier => the phasor at station x integrates the DELAYED source step
n - x/(vp*dt), so a growing source reads as a spatial decay of slope g/vp.  numpy+stdlib, read-only."""
import json
import os
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
RUNGS = ("t1e-2", "t1e-4", "t1e-6")
NEEDLES = ("beta", "alpha", "span", "f0")

def ols(xv, yv):
    (m, c), *_ = np.linalg.lstsq(np.vstack([xv, np.ones_like(xv)]).T, yv, rcond=None)
    return float(m), float(c)

def scalars(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from scalars(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from scalars(v, f"{path}[{i}]")
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        yield path, float(obj)

def pick(obj, key, prefer="headline"):
    hits = [(p, v) for p, v in scalars(obj) if p.split(".")[-1].lower() == key]
    return ([h for h in hits if prefer in h[0]] or hits or [(key, float("nan"))])[0]

def load_energy(path):
    with open(path) as fh:
        header = [c.strip() for c in fh.readline().strip().split(",")]
    idx = next((i for i, h in enumerate(header) if h.lower() == "energy_j"), len(header) - 1)
    print(f"  header[{os.path.basename(path)}] = {header} -> col {idx} '{header[idx]}'")
    arr = np.loadtxt(path, delimiter=",", skiprows=1)
    return arr[:, 0].astype(int), arr[:, idx]

def model(xv, steps, lnv, win, vp, f, dt, carrier=True):
    """s(x) = sum_{n0}^{n1-1} A(n - x/(vp dt)) exp(-i2pi f n dt), A = exp(lnU/2); carrier=False drops the receive-side carrier (carrier delayed too -> plain envelope sum)."""
    n = np.arange(win[0], win[1], dtype=float)
    tau = xv / (vp * dt)
    env = np.exp(0.5 * np.stack([np.interp(n - t, steps, lnv) for t in tau]))
    return (env @ np.exp(-2j * np.pi * f * n * dt) if carrier else env.sum(axis=1)), tau

def slopes(xv, sv, lv, win, vp, fr, dt):
    """{carrier: (alpha = -d ln|s|/dx, |s|last/|s|first, tau)} for both model variants."""
    out = {}
    for car in (True, False):
        s, tau = model(xv, sv, lv, win, vp, fr, dt, car)
        out[car] = (-ols(xv, np.log(np.abs(s)))[0], abs(s[-1]) / abs(s[0]), tau)
    return out

def main():
    npz = np.load(os.path.join(OUT, "s1_t1e-4_capture.npz"), allow_pickle=True)
    x, on_v, tail_v = npz["x"].astype(float), npz["on_v"], npz["tail_v"]
    f0, dt = float(npz["f0"]), float(npz["dt"])
    on_w, tail_w = [[int(v) for v in npz[k]] for k in ("on_window", "tail_window")]
    tag = lambda r: ("CONFIRMED (within 20%)" if abs(r - 1) <= 0.20 else
                     "PARTIAL (within factor 2)" if 0.5 <= r <= 2.0 else "REFUTED (>factor 2)")
    print(f"capture: {x.size} stations x=[{x[0]:.6g},{x[-1]:.6g}] m f0={f0!r} dt={dt!r}")
    print(f"  on_window={on_w} tail_window={tail_w} carrier cycles/window="
          f"{f0 * dt * (on_w[1] - on_w[0]):.6f} (integer -> on-bin null for a flat envelope)")
    print("\n== result-json keys matching beta/alpha/span/f0/f ==")
    rows = {}
    for rung in RUNGS:
        with open(os.path.join(OUT, f"s1_{rung}_result.json")) as fh:
            rows[rung] = json.load(fh)
        hits = [(p, v) for p, v in scalars(rows[rung])
                if any(nd in p.split(".")[-1].lower() for nd in NEEDLES)
                or p.split(".")[-1].lower() == "f"]
        print(f" [{rung}] " + "; ".join(f"{p}={v!r}" for p, v in hits))
    print("\n== A) naive alpha_pred = g/vp, drive-on window ==")
    print("%-7s %12s %13s %11s %13s %11s %11s %7s" % ("rung", "dlnU/dstep", "g [1/s]", "beta [1/m]", "vp [m/s]", "alpha_pred", "alpha_rep", "ratio"))
    cache, apred = {}, {}
    for rung in RUNGS:
        steps, u = load_energy(os.path.join(OUT, f"s1_{rung}_energy.csv"))
        lnu = np.log(np.maximum(u, 1e-300))
        m = (steps >= on_w[0]) & (steps < on_w[1]) & (u > 0)
        sl = ols(steps[m].astype(float), lnu[m])[0]
        pf, fr = pick(rows[rung], "f0")
        pb, beta = pick(rows[rung], "beta")
        pa, alpha_rep = pick(rows[rung], "alpha")
        vp = 2 * np.pi * fr / beta
        apred[rung], cache[rung] = 0.5 * sl / dt / vp, (steps, lnu, u, vp, fr)
        print("%-7s %12.6e %13.6e %11.5f %13.6e %11.6f %11.6f %7.4f" % (rung, sl,
              0.5 * sl / dt, beta, vp, apred[rung], alpha_rep, apred[rung] / alpha_rep))
        if rung == "t1e-4":
            print(f"   used: {pf}={fr!r} {pb}={beta!r} {pa}={alpha_rep!r} on_window={on_w}")
    print("\n== B) measured drive-on phasor, t1e-4 ==")
    lnm = np.log(np.abs(on_v)); sl, ic = ols(x, lnm); am = -sl
    dev = float(np.max(np.abs(lnm - (sl * x + ic))))
    print(f"  on_v[0]={on_v[0]:.6g} |v|={abs(on_v[0]):.7g}  on_v[-1]={on_v[-1]:.6g} |v|={abs(on_v[-1]):.7g}"
          f"  larger end={'FIRST' if abs(on_v[0]) > abs(on_v[-1]) else 'LAST'}")
    print(f"  OLS d ln|on_v|/dx = {sl:+.6f} 1/m => alpha_meas = {am:.6f} 1/m  "
          f"|on_v[-1]|/|on_v[0]| = {abs(on_v[-1]) / abs(on_v[0]):.6f}")
    print(f"  max |dev| of ln|on_v| from that straight line = {dev:.6f} ln-units "
          f"({(np.exp(dev) - 1) * 100:.3f}% in |V|)")
    steps, lnu, u, vp, fr = cache["t1e-4"]
    sv, lv = steps[u > 0].astype(float), lnu[u > 0]
    labs = ("spec (VOID: exact 4.000 cycle window -> on-bin null) -- not a"
            " discriminator", "null-free (carrier delayed)")
    print("\n== C) forward model, drive-on ==")
    mon = slopes(x, sv, lv, on_w, vp, fr, dt)
    for car, lab in zip((True, False), labs):
        print(f"  {lab:31s} alpha={mon[car][0]:+9.6f} 1/m ratio/meas={mon[car][0] / am:+.4f}"
              f"  |s|ratio={mon[car][1]:.6f} (meas {abs(on_v[-1]) / abs(on_v[0]):.6f})")
    t = mon[True][2]
    print(f"  delay last/first station = {t[-1]:.2f}/{t[0]:.2f} steps "
          f"({t[-1] * dt * 1e9:.3f}/{t[0] * dt * 1e9:.3f} ns)")
    win = float(on_w[1] - on_w[0])
    print(f"  delay across the window: delay steps / window steps = "
          f"{t[-1]:.2f}/{win:.0f} = {100.0 * t[-1] / win:.1f}% of the window"
          f" -> alpha here is decay-by-delay, not absorption")
    print("\n== D) tail: naive g/vp vs forward model (alpha = -d ln|V|/dx; alpha<0 = growth) ==")
    mt = (steps >= tail_w[0]) & (u > 0); at = -ols(x, np.log(np.abs(tail_v)))[0]
    ap = 0.5 * ols(steps[mt].astype(float), lnu[mt])[0] / dt / vp
    print(f"  naive alpha_pred = {ap:+.6f} 1/m   measured alpha_tail = {at:+.6f} 1/m   "
          f"ratio={ap / at:.4f}   |V|first/last meas={abs(tail_v[0]) / abs(tail_v[-1]):.6f}")
    mta = slopes(x, sv, lv, tail_w, vp, fr, dt)
    for car, lab in zip((True, False), labs):
        print(f"  {lab:31s} alpha={mta[car][0]:+9.6f} 1/m sign="
              f"{'SAME' if np.sign(mta[car][0]) == np.sign(at) else 'OPPOSITE'} "
              f"ratio/meas={mta[car][0] / at:+.4f}  |V|ratio={mta[car][1]:.6f} "
              f"(meas {abs(tail_v[-1]) / abs(tail_v[0]):.6f})")
    print("\n== E) verdict ==")
    print(f"  drive-on g/vp  ratio={apred['t1e-4'] / am:.4f} -> {tag(apred['t1e-4'] / am)}")
    print(f"  drive-on model null-free={mon[False][0] / am:.4f} -> {tag(mon[False][0] / am)}")
    print(f"  tail     g/vp  ratio={ap / at:.4f} -> {tag(ap / at)}")
    print(f"  tail     model null-free={mta[False][0] / at:.4f} -> {tag(mta[False][0] / at)}")
    print("  spec variant VOID (on-bin null at 4.000000 carrier cycles/window)")

if __name__ == "__main__": main()
