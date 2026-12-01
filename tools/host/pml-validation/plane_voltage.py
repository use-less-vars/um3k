"""Station-plane -> port voltage adapter for the Stage-0 PEC-box validation.

POST-PROCESSING ONLY.  Nothing here touches the solver; it rebuilds the port
voltage that ``emfit.studies.microstrip_wave`` measures live when the plane
dump is off, and then fits forward/backward waves to it.

Provenance, line by line:

* The production station voltage is
  ``edge_path_voltage(stepper.e, column_path(cc, ix, j_centre, 0, k_strip))``
  -- emfit/studies.py:2495 / :2510 (via ``_load_z_eff`` at :2508).
* ``column_path`` (emfit/ports.py:253) walks +z from node layer 0 (ground
  plane) to ``k_strip``, each segment taken with its own orientation and all
  signs +1; its docstring states no dz multiply is needed.
* The plane arrays written by the dump have the axes of
  ``emfit.modal_harness.station_planes`` (emfit/studies.py:2795-2817):
  ``plane_Ez`` is (n_station, cc.nyn, cc.nz) -- [station, y-node, z-cell].
* ``plane_convention`` in the same payload states that the entries are mesh
  line integrals (E.dl), so, exactly as for the live voltage, no extra dz
  factor is applied here.
* ``fit_line`` (emfit/ports.py:1136-1152) models
  ``v(z) = a*exp(-(alpha+1j*beta)z) + b*exp(+(alpha+1j*beta)z)`` on ABSOLUTE
  z, so ``LineFit.gamma = b/a`` is the reflection coefficient at z = 0 and
  ``gamma(z) = gamma*exp(2*(alpha+1j*beta)*z)``.  A PEC wall at z = L forces
  ``gamma(L) = -1`` exactly, which is the Stage-0 anchor.

Imports numpy and emfit.ports only, so this module works without the
compiled kernel.
"""

from __future__ import annotations

import numpy as np

from emfit.ports import fit_line

__all__ = ["plane_voltage", "gamma_from_planes", "local_extrema",
           "envelope_pairs", "envelope_analysis", "residual_spectrum"]


def plane_voltage(planes, *, j_centre, n_sub):
    """V at every station: the ground->strip line integral in the column
    y = j_centre, i.e. sum of plane_Ez over z-cells 0..n_sub-1 (no dz)."""
    ez = np.asarray(planes["plane_Ez"], dtype=complex)
    if ez.ndim != 3:
        raise ValueError("plane_Ez must be (n_plane, nyn, nz), got %r" % (ez.shape,))
    j_centre = int(j_centre)
    n_sub = int(n_sub)
    if not 0 <= j_centre < ez.shape[1]:
        raise ValueError("j_centre=%d outside %d y node layers" % (j_centre, ez.shape[1]))
    if not 1 <= n_sub <= ez.shape[2]:
        raise ValueError("n_sub=%d outside %d z cells" % (n_sub, ez.shape[2]))
    return ez[:, j_centre, :n_sub].sum(axis=1)          # line integral, no dz


def gamma_from_planes(planes, *, j_centre, n_sub, wall_x=None, n_wave=2):
    """Two-wave fit of the rebuilt voltage -> reflection data as a dict."""
    z = np.asarray(planes["plane_station_x"], dtype=float).ravel()
    v = plane_voltage(planes, j_centre=j_centre, n_sub=n_sub)
    fit2 = fit_line(z, v, n_wave=2)
    fit1 = fit_line(z, v, n_wave=1)
    alpha = float(fit2.alpha) if fit2.alpha is not None else 0.0
    beta = float(fit2.beta)
    gamma = complex(fit2.gamma)
    out = dict(
        n_stations=int(z.size), z_first=float(z[0]), z_last=float(z[-1]),
        span=float(z[-1] - z[0]), j_centre=int(j_centre), n_sub=int(n_sub),
        beta=beta, alpha=alpha, alpha_reported=bool(fit2.alpha is not None),
        beta_one_wave=float(fit1.beta),
        beta_sigma=fit2.beta_sigma, alpha_sigma=fit2.alpha_sigma, rho=fit2.rho,
        amp_forward=float(abs(fit2.forward)), amp_backward=float(abs(fit2.backward)),
        gamma_ref_re=float(gamma.real), gamma_ref_im=float(gamma.imag),
        abs_gamma=float(abs(gamma)), phase_deg_ref=float(np.degrees(np.angle(gamma))),
        residual_two_wave=float(fit2.residual), residual_one_wave=float(fit1.residual),
        wall_x=None, gamma_wall_re=None, gamma_wall_im=None,
        abs_gamma_wall=None, phase_deg_wall=None, dphase_deg_per_rad_per_m=None,
    )
    if wall_x is not None:
        wall_x = float(wall_x)
        gw = gamma * np.exp(2.0 * (alpha + 1j * beta) * wall_x)
        out.update(
            wall_x=wall_x, gamma_wall_re=float(gw.real), gamma_wall_im=float(gw.imag),
            abs_gamma_wall=float(abs(gw)), phase_deg_wall=float(np.degrees(np.angle(gw))),
            dphase_deg_per_rad_per_m=float(np.degrees(2.0 * wall_x)),
        )
    # Additive, model-free: the standing-wave ENVELOPE of |V(z)|, read straight
    # off the profile.  Nothing in it is taken from the fit above, so it can be
    # compared against the fit instead of inheriting it.
    out["envelope"] = envelope_analysis(z, v, wall_x=wall_x)
    return out


# ---------------------------------------------------------------------------
# model-free envelope: |V(z)| extrema -> (|a|, |b|) -> decay, no alpha involved
# ---------------------------------------------------------------------------

def _lsq_line(x, y):
    """Least-squares line y = intercept + slope*x -> (slope, intercept, se).

    ``se`` is the slope's standard error with ``n - 2`` degrees of freedom, and
    is ``None`` when there are not enough points for one -- two points fix a
    line exactly and carry NO information about its uncertainty, so this must
    never return 0.0 there.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = int(x.size)
    if n < 2:
        return None, None, None
    xm, ym = float(x.mean()), float(y.mean())
    sxx = float(((x - xm) ** 2).sum())
    if sxx <= 0.0:
        return None, None, None
    slope = float(((x - xm) * (y - ym)).sum() / sxx)
    intercept = float(ym - slope * xm)
    if n < 3:
        return slope, intercept, None
    resid = y - (intercept + slope * x)
    s2 = float((resid ** 2).sum()) / (n - 2)
    return slope, intercept, float(np.sqrt(s2 / sxx))


def local_extrema(mag, *, rel_tol=1e-12):
    """Local maxima/minima of |V| over STATION INDEX, plateau-tolerant.

    A station is an extremum only if its value is strictly above (below) both
    neighbours.  Equal neighbouring stations -- a flat top, a clipped lobe, or
    two stations landing on the same sample -- would make that test fail for
    every station in the plateau and lose a real extremum, so adjacent samples
    that agree to within ``rel_tol * max|V|`` are first collapsed into ONE
    representative (the middle index, the mean value) and the test is applied
    to the collapsed sequence.

    The two end stations are never reported: a lobe that is still rising at the
    last station is not a maximum, and calling it one would invent an extremum
    the record does not contain.

    Returns a list of ``{"index", "kind", "value"}`` in station order.
    """
    mag = np.asarray(mag, dtype=float).ravel()
    if mag.size < 3:
        return []
    if not np.all(np.isfinite(mag)):
        raise ValueError("|V| has non-finite entries: no envelope to read")
    scale = float(np.max(np.abs(mag)))
    if scale == 0.0:
        raise ValueError("|V| is identically zero: no envelope to read")
    tol = float(rel_tol) * scale
    reps = []                                   # (index, value) per plateau
    i, n = 0, int(mag.size)
    while i < n:
        j = i
        while j + 1 < n and abs(mag[j + 1] - mag[i]) <= tol:
            j += 1
        reps.append(((i + j) // 2, float(mag[i:j + 1].mean())))
        i = j + 1
    out = []
    for k in range(1, len(reps) - 1):
        index, value = reps[k]
        below, above = reps[k - 1][1], reps[k + 1][1]
        if value > below and value > above:
            out.append(dict(index=int(index), kind="max", value=value))
        elif value < below and value < above:
            out.append(dict(index=int(index), kind="min", value=value))
    return out


def envelope_pairs(z, mag):
    """Adjacent (max, min) extrema -> envelope amplitudes.

    For ``v = a*exp(-(alpha+1j*beta)z) + b*exp(+(alpha+1j*beta)z)`` the maxima
    of |v| trace ``|a| + |b|`` and the minima ``|a| - |b|``, so

        M = amp_a + amp_b,  m = amp_a - amp_b
        amp_a = (M + m)/2,  amp_b = (M - m)/2,  |G_local| = amp_b/amp_a

    ``|G_local|`` is the reflection magnitude AT ``z_bar`` (the pair's midpoint),
    i.e. ``|B/A|*exp(2*alpha*z_bar)``: it is not yet de-embedded to the wall.
    """
    z = np.asarray(z, dtype=float).ravel()
    mag = np.asarray(mag, dtype=float).ravel()
    if z.size != mag.size:
        raise ValueError("z has %d stations, |V| has %d" % (z.size, mag.size))
    ext = local_extrema(mag)
    pairs = []
    for k in range(len(ext) - 1):
        a, b = ext[k], ext[k + 1]
        if a["kind"] == b["kind"]:
            continue                        # two maxima in a row: not a pair
        hi, lo = (a, b) if a["kind"] == "max" else (b, a)
        big, small = hi["value"], lo["value"]
        amp_a = 0.5 * (big + small)
        amp_b = 0.5 * (big - small)
        pairs.append(dict(
            pair=len(pairs),
            i_max=int(hi["index"]), i_min=int(lo["index"]),
            z_max=float(z[hi["index"]]), z_min=float(z[lo["index"]]),
            z_bar=0.5 * (z[hi["index"]] + z[lo["index"]]),
            max_value=float(big), min_value=float(small),
            amp_a=float(amp_a), amp_b=float(amp_b),
            abs_gamma_local=(float(amp_b / amp_a) if amp_a > 0.0 else None),
            max_first=bool(hi["index"] < lo["index"]),
        ))
    return pairs


def envelope_analysis(z, v, wall_x=None):
    """Fully model-free reading of the standing-wave envelope.

    Three statements, each computed from |V(z)| alone and from no fit output:

    * ``|G_local|`` vs ``z_bar``: slope [1/m], standard error, mean, and a
      LINEAR extrapolation to the wall -- reported as an extrapolation, because
      over the few available pairs a straight line and the exponential the
      model implies are not distinguishable;
    * ``alpha_a``: slope of ``ln|a|`` vs ``z_bar``, negated -- the decay of the
      forward envelope;
    * ``alpha_b``: slope of ``ln|b|`` vs ``z_bar`` -- the GROWTH of the backward
      envelope, which the two-wave model says is the same alpha.

    Two estimates of one number from two independent curves.  Their bracket is
    the honest error bar of the envelope method; it is NOT the fit's
    ``alpha_sigma`` (which is a covariance output, and equals the beta sigma by
    construction).
    """
    z = np.asarray(z, dtype=float).ravel()
    v = np.asarray(v, dtype=complex).ravel()
    mag = np.abs(v)
    ext = local_extrema(mag)
    pairs = envelope_pairs(z, mag)
    out = dict(
        n_extrema=len(ext),
        n_max=int(sum(1 for k in ext if k["kind"] == "max")),
        n_min=int(sum(1 for k in ext if k["kind"] == "min")),
        n_pairs=len(pairs), extrema=ext, pairs=pairs,
        slope_per_m=None, slope_se_per_m=None, intercept_abs_gamma=None,
        mean_abs_gamma=None, extrap_z=None, extrap_abs_gamma=None,
        extrap_label=None, extrap_distance_m=None,
        alpha_a=None, alpha_a_se=None, alpha_a_points=0, alpha_a_dof=0,
        alpha_b=None, alpha_b_se=None, alpha_b_points=0, alpha_b_dof=0,
        alpha_bracket=None,
    )
    if not pairs:
        return out

    zb = np.array([p["z_bar"] for p in pairs], dtype=float)
    ga = np.array([np.nan if p["abs_gamma_local"] is None
                   else p["abs_gamma_local"] for p in pairs], dtype=float)
    ok = np.isfinite(ga)
    if ok.sum() >= 2:
        slope, intercept, se = _lsq_line(zb[ok], ga[ok])
        out.update(slope_per_m=slope, slope_se_per_m=se,
                   intercept_abs_gamma=intercept,
                   mean_abs_gamma=float(ga[ok].mean()))
        if wall_x is not None:
            z_target, label = float(wall_x), "linear extrapolation to the wall"
        else:
            z_target, label = float(z[-1]), "linear extrapolation to span end (no wall given)"
        out.update(extrap_z=z_target, extrap_label=label,
                   extrap_abs_gamma=(None if slope is None
                                     else float(intercept + slope * z_target)),
                   extrap_distance_m=float(z_target - zb[ok][-1]))

    def _decay(amplitudes, sign, prefix):
        values = np.array(amplitudes, dtype=float)
        good = values > 0.0
        if good.sum() < 2:
            return
        slope, _, se = _lsq_line(zb[good], np.log(values[good]))
        if slope is None:
            return
        out[prefix] = float(-sign * slope)   # alpha_a = -d(ln a)/dz, alpha_b = +d(ln b)/dz
        out[prefix + "_se"] = se
        out[prefix + "_points"] = int(good.sum())
        out[prefix + "_dof"] = int(max(0, good.sum() - 2))

    _decay([p["amp_a"] for p in pairs], +1.0, "alpha_a")
    _decay([p["amp_b"] for p in pairs], -1.0, "alpha_b")
    est = [a for a in (out["alpha_a"], out["alpha_b"]) if a is not None]
    if len(est) == 2:
        out["alpha_bracket"] = [float(min(est)), float(max(est))]
    return out


# ---------------------------------------------------------------------------
# what the n_wave fit LEFT BEHIND, scanned in axial wavenumber
# ---------------------------------------------------------------------------

def residual_spectrum(z, v, *, n_wave=2, n_trials=241,
                      reading_min_coherence=0.30):
    """Project the fit RESIDUAL onto ``exp(+1j*B*z)`` over a grid of B.

    A third axial wave is the natural explanation for a two-wave fit that
    leaves structure behind (mode mixture, free-ringing leakage).  The direct
    test -- refitting with three waves -- is NOT available here:
    ``emfit.ports.fit_line`` refuses any ``n_wave`` outside (1, 2)
    (emfit/ports.py:1109-1111) and nothing under emfit/ is edited for this
    harness.  So the third wave is looked for by PROJECTION instead of by
    refitting: subtract the ``n_wave`` model, then measure how coherent the
    residual is with a unit wave at each trial wavenumber B,

        coherence(B) = |<e^{iBz}, r>| / (||e^{iBz}|| * ||r||)   in [0, 1],

    0 = the residual is orthogonal to that axial wave, 1 = the residual IS
    that axial wave.  B runs over ``0 .. 2*beta``: the model's own beta sits
    inside that band, and a peak at B far from beta is a wave the fit could
    not absorb.

    The reading is a comparison of two measured numbers, not a gate: the
    largest coherence INSIDE the axial band (``|B| <= 2*(2*pi/span)``, i.e.
    the same wave, unresolved) against the largest OUTSIDE it.  A coherent
    non-axial peak means mode mixture / leakage, so the reported alpha is at
    least partly an estimator artefact; a residual with no coherent peak is
    broadband, which is what a genuinely distributed loss leaves behind.
    ``reading_min_coherence`` is the stated reading threshold, printed with the
    numbers it judges.
    """
    z = np.asarray(z, dtype=float).ravel()
    v = np.asarray(v, dtype=complex).ravel()
    if z.size != v.size:
        raise ValueError("z has %d stations, v has %d" % (z.size, v.size))
    if z.size < 3:
        raise ValueError("need at least 3 stations for a residual spectrum")
    n_trials = int(n_trials)
    if n_trials < 3:
        raise ValueError("n_trials=%d: need at least 3" % n_trials)
    n_wave = int(n_wave)
    fit = fit_line(z, v, n_wave=n_wave)
    alpha = 0.0 if fit.alpha is None else float(fit.alpha)
    beta = float(fit.beta)
    k = alpha + 1j * beta
    model = complex(fit.forward) * np.exp(-k * z)
    if n_wave == 2:
        model = model + complex(fit.backward) * np.exp(+k * z)
    r = v - model
    r_norm = float(np.sqrt(float(np.sum(np.abs(r) ** 2))))
    v_norm = float(np.sqrt(float(np.sum(np.abs(v) ** 2))))
    span = float(z[-1] - z[0])
    B = np.linspace(0.0, 2.0 * beta, n_trials) if beta > 0.0 \
        else np.zeros(n_trials)
    coh = np.zeros(n_trials, dtype=float)
    if r_norm > 0.0:
        e_norm = float(np.sqrt(float(z.size)))
        for i in range(n_trials):
            coh[i] = float(abs(np.vdot(np.exp(1j * B[i] * z), r))
                           / (e_norm * r_norm))
    peaks = []
    for i in range(1, n_trials - 1):
        if coh[i] > 0.0 and coh[i] >= coh[i - 1] and coh[i] >= coh[i + 1]:
            peaks.append(dict(
                B=float(B[i]), coherence=float(coh[i]),
                wavelength_m=(None if B[i] <= 0.0
                              else float(2.0 * np.pi / B[i])),
                B_over_beta=(float(B[i] / beta) if beta > 0.0 else None),
            ))
    peaks.sort(key=lambda p: p["coherence"], reverse=True)
    peaks = peaks[:3]
    resolution = float(2.0 * np.pi / span) if span > 0.0 else 0.0
    band_b_max = 2.0 * resolution
    low = B <= band_b_max
    coh_low = float(coh[low].max()) if bool(low.any()) else 0.0
    coh_out = float(coh[~low].max()) if bool((~low).any()) else 0.0
    if coh_out > coh_low and coh_out >= float(reading_min_coherence):
        i_out = int(np.arange(n_trials)[~low][int(np.argmax(coh[~low]))])
        b_out = float(B[i_out])
        reading = ("MODE MIXTURE / free-ringing leakage: the residual is coherent"
                   " at B = %.4f rad/m (%s beta, wavelength %.4f mm) with"
                   " coherence %.4f > %.4f inside the axial band -> a third"
                   " axial wave the %d-wave model cannot absorb, so the alpha it"
                   " reports is at least partly an ESTIMATOR ARTEFACT."
                   % (b_out,
                      "n/a" if beta <= 0.0 else "%.3f x" % (b_out / beta),
                      (float(2.0 * np.pi / b_out) * 1e3 if b_out > 0.0
                       else float("inf")), coh_out, coh_low, n_wave))
    else:
        reading = ("SMOOTH: no coherent non-axial wave in the residual"
                   " (coherence %.4f outside the axial band vs %.4f inside), so"
                   " the left-over is broadband -- consistent with DISTRIBUTED"
                   " LOSS rather than with a second mode."
                   % (coh_out, coh_low))
    return dict(
        n_wave=n_wave, n_stations=int(z.size), span=span,
        beta=beta, alpha=alpha, n_trials=n_trials,
        v_rms=float(v_norm / np.sqrt(float(z.size))),
        residual_rms=float(r_norm / np.sqrt(float(z.size))),
        residual_relative=float(r_norm / v_norm) if v_norm > 0.0 else None,
        b_first=float(B[0]), b_last=float(B[-1]), resolution=resolution,
        band_b_max=float(band_b_max), coh_low=coh_low, coh_out=coh_out,
        peaks=peaks, reading=reading,
        reading_min_coherence=float(reading_min_coherence),
        b_grid=[float(b) for b in B], coherence=[float(c) for c in coh],
    )
