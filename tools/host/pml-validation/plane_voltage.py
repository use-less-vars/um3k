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

__all__ = ["plane_voltage", "gamma_from_planes"]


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
        beta=beta, alpha=alpha, beta_one_wave=float(fit1.beta),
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
    return out
