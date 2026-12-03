#!/usr/bin/env python3
"""v7b section 13 -- the noise model behind the real-sample estimate, recomputed.

MODEL/SYNTHETIC.  No measured record is read, written or simulated as measured.
Every number quoted in section 13 of docs/analysis/v7b_architecture_decision.md
is printed by this script, on its own labelled line.  Deterministic: every
random draw comes from a printed seed.

Provenance of the template (one source, no second opinion):
  emfit/evolve.py:64-73            ricker(t, t0, fmax) = (1-2a^2)exp(-a^2),
                                   a = pi*fmax*(t - t0)          [the solver's]
  emfit/studies.py:4017-4018       drives it as ricker(n*dt, 2/f_pulse, f_pulse)
  tools/host/pulse-reflection/run_pulse.py:46   DT_FROZEN = 5.084199652082656e-13
  tools/host/pulse-reflection/run_pulse.py:52   NSTEPS    = 3200
  tools/host/pulse-reflection/run_pulse.py:53   F_PULSE   = 5.83e9

Model, the whole of it:
    r_n = Re(D) s_n - Im(D) H(s)_n + e_n,   e_n white real, var = sigma^2
    X   = [s, -H(s)]   (real, 3200 x 2),   beta = [Re D, Im D]^T
    beta_hat = (X'X)^-1 X' r
The Hilbert transform H is implemented here by FFT (numpy only, NO scipy):
multiplier -j for 0 < k < N/2, +j for N/2 < k < N, 0 at DC and at Nyquist.
Two designs are formed and both are reported:
    X_circ : H(s) from the FFT on the record itself (circular operator)
    X_ext  : H(s) from the FFT on the template extended to 8*NSTEPS samples and
             restricted to the record (non-circular); the extended value is
             shown converged over 2x/4x/8x/16x padding in (f).
X_ext is the PRIMARY design used for (b), (c) and the Monte Carlo of (d): it is
the one that reproduces the document's quadrature column energy 100.9431.
"""
import math

import numpy as np

# ---------------------------------------------------------------- constants
DT = 5.084199652082656e-13          # run_pulse.py:46  DT_FROZEN
NSTEPS = 3200                       # run_pulse.py:52  NSTEPS
F_PULSE = 5.83e9                    # run_pulse.py:53  F_PULSE
NPAD = 8 * NSTEPS                   # extension used for the non-circular H(s)

F0 = 5.8224e9                       # declared analysis frequency (Hz)
TAU = 7.3e-12                       # declared delay (s)
H_MAG = 0.6200                      # declared |H|
OMEGA0 = 2.0 * math.pi * F0

SIGMA = 1.0e-3                      # DECLARED white real noise level on r_n
SEED_MC400 = 20261013
SEED_MC4000 = 20261014
SEED_Z = 20261015
N_Z = 256                           # size of the empirical noise-covariance run
N_Z_REAL = 4000                     # realisations for that run
N_CHUNK = 400                       # MC chunk size (part of the RNG stream)

# numbers quoted in the document's earlier section, restated for comparison
DOC_SPP = 100.9439
DOC_SQQ = 100.9431
DOC_CROSS = -1.2e-15
DOC_SIGMA_ARG = 4.6068e-4
DOC_SIGMA_ABS = 2.8562e-4
DOC_MC_ARG_400 = 4.7401e-4
DOC_MC_ABS_400 = 2.9444e-4


def P(label, value, fmt="%.10e"):
    """One labelled number per line -- the transcript is the evidence."""
    print(f"{label:<58s} {fmt % value}")


def ricker(t, t0, fmax):
    """emfit/evolve.py:64-73, verbatim algebra."""
    a = np.pi * fmax * (t - t0)
    return (1.0 - 2.0 * a * a) * np.exp(-a * a)


def hilbert_fft(x):
    """Discrete Hilbert transform by FFT.  numpy only; no scipy.

    Multiplier m_k = -j (0<k<N/2), +j (N/2<k<N), 0 at k=0 and k=N/2.
    """
    x = np.asarray(x, dtype=float)
    n = x.shape[-1]
    m = np.zeros(n, dtype=complex)
    m[1:n // 2] = -1j
    m[n // 2 + 1:] = 1j
    return np.fft.ifft(np.fft.fft(x, axis=-1) * m, axis=-1).real


# ---------------------------------------------------------------- (0) template
print("=" * 78)
print("v7b section 13 -- noise model and Monte Carlo check (MODEL/SYNTHETIC)")
print("=" * 78)
print("template source: emfit/evolve.py:64-73, driven as emfit/studies.py:4017-4018")
print("constants:       run_pulse.py:46 DT_FROZEN, :52 NSTEPS, :53 F_PULSE")
print("Hilbert:         FFT multiplier -j/+j, 0 at DC and Nyquist (implemented here)")
print("declared noise:  sigma = %.1e on the real record r_n" % SIGMA)
print("seeds:           MC N=400 seed %d, MC N=4000 seed %d, noise-cov seed %d"
      % (SEED_MC400, SEED_MC4000, SEED_Z))

t = np.arange(NSTEPS) * DT
T0 = 2.0 / F_PULSE                  # studies.py:4013-4018: the peak, 2/f_pulse
t_ext = np.arange(NPAD) * DT

s = ricker(t, T0, F_PULSE)
q_circ = hilbert_fft(s)
q_ext = hilbert_fft(ricker(t_ext, T0, F_PULSE))[:NSTEPS]

spp = float(np.sum(s * s))
sqq_circ = float(np.sum(q_circ * q_circ))
sqq_ext = float(np.sum(q_ext * q_ext))
spq_circ = float(np.sum(s * q_circ))
spq_ext = float(np.sum(s * q_ext))

print()
print("-- (0) template ------------------------------------------------------------")
print(f"{'NSTEPS':<58s} {NSTEPS}")
P("DT_FROZEN", DT)
P("F_PULSE", F_PULSE)
P("t0 = 2/f_pulse (s)", T0)
P("sum(s)", float(np.sum(s)))
P("sum(s**2)  [template energy Spp]", spp, "%.16f")
P("sum(s**2) rounded to 4 dp", round(spp, 4), "%.4f")
print(f"{'Spp reproduces 100.9439 to 4 dp':<58s} {abs(spp - DOC_SPP) < 5e-5}")
P("sum(H_circ(s)**2)  [circular quadrature energy]", sqq_circ, "%.16f")
P("sum(H_ext(s)**2)   [extended quadrature energy]", sqq_ext, "%.16f")
P("cross term s'H_circ(s)", spq_circ)
P("cross term s'H_ext(s)", spq_ext)
P("|Sqq_ext - 100.9431|", abs(sqq_ext - DOC_SQQ), "%.3e")
P("(Spp - Sqq_ext)/Spp  [finite-record Hilbert deficit]", (spp - sqq_ext) / spp, "%.6e")

# ---------------------------------------------------------------- (a) design
X = np.column_stack([s, -q_ext])                # PRIMARY design X = [s, -H(s)]
Xc = np.column_stack([s, -q_circ])
M = X.T @ X
Mc = Xc.T @ Xc
cond_M = float(np.linalg.cond(M))
det_M = float(np.linalg.det(M))
mu = np.linalg.eigvalsh(M)

print()
print("-- (a) design X = [s, -H(s)] and X'X --------------------------------------")
P("X'X[0,0] = sum s^2", M[0, 0], "%.16f")
P("X'X[0,1] = -sum s*H(s)", M[0, 1])
P("X'X[1,0] = -sum s*H(s)", M[1, 0])
P("X'X[1,1] = sum H(s)^2", M[1, 1], "%.16f")
P("|X'X[0,1]| / sqrt(X'X[0,0]*X'X[1,1])  [relative off-diag]",
  abs(M[0, 1]) / math.sqrt(M[0, 0] * M[1, 1]))
P("det(X'X)", det_M, "%.16f")
P("cond(X'X) = mu_max/mu_min", cond_M, "%.16f")
P("mu_min(X'X)", float(mu[0]), "%.16f")
P("mu_max(X'X)", float(mu[1]), "%.16f")
print("X_circ: X'X = [[%.16f, %.3e], [%.3e, %.16f]]" % (Mc[0, 0], Mc[0, 1], Mc[1, 0], Mc[1, 1]))
P("cond(X_circ'X_circ)", float(np.linalg.cond(Mc)), "%.16f")

# ---------------------------------------------------------------- (b) truth
D_true = H_MAG * np.exp(-1j * OMEGA0 * TAU)
arg_true = float(np.angle(D_true))
beta_true = np.array([D_true.real, D_true.imag])

r = beta_true[0] * s - beta_true[1] * q_ext     # noiseless record = X beta_true
beta_hat0 = np.linalg.solve(M, X.T @ r)         # THE estimator, no noise
D_hat0 = beta_hat0[0] + 1j * beta_hat0[1]

print()
print("-- (b) declared truth and the noiseless estimate --------------------------")
P("omega0 = 2*pi*5.8224e9 (rad/s)", OMEGA0)
P("tau (s)", TAU)
P("|H| declared", H_MAG)
P("arg H declared = -omega0*tau (rad)", -OMEGA0 * TAU)
P("Re D_true", D_true.real)
P("Im D_true", D_true.imag)
P("|D_true|", abs(D_true))
P("arg D_true (rad)", arg_true)
P("Re D_hat, noiseless", D_hat0.real)
P("Im D_hat, noiseless", D_hat0.imag)
P("abs error |D_hat - D_true|", abs(D_hat0 - D_true), "%.3e")
P("rel error |D_hat - D_true|/|D_true|", abs(D_hat0 - D_true) / abs(D_true), "%.3e")
P("max |r - X beta_true|  [model consistency of the record]",
  float(np.max(np.abs(r - X @ beta_true))), "%.3e")

# ---------------------------------------------------------------- (c) predicted
C = SIGMA ** 2 * np.linalg.inv(M)               # Cov(beta) = sigma^2 (X'X)^-1
sig_re = math.sqrt(C[0, 0])
sig_im = math.sqrt(C[1, 1])
rho_cov = C[0, 1] / math.sqrt(C[0, 0] * C[1, 1])
lam, vec = np.linalg.eigh(C)

J_abs = np.array([D_true.real / abs(D_true), D_true.imag / abs(D_true)])
sig_abs = math.sqrt(float(J_abs @ C @ J_abs))
J_arg = np.array([-D_true.imag / abs(D_true) ** 2, D_true.real / abs(D_true) ** 2])
sig_arg = math.sqrt(float(J_arg @ C @ J_arg))

print()
print("-- (c) predicted uncertainty, sigma = %.1e --------------------------------" % SIGMA)
print("propagation: first-order (delta) method, Cov(beta) = sigma^2 (X'X)^-1,")
print("  sigma_|D|  = sqrt(J_abs C J_abs'),  J_abs = [ReD/|D|, ImD/|D|]")
print("  sigma_arg  = sqrt(J_arg C J_arg'),  J_arg = [-ImD/|D|^2, ReD/|D|^2]")
P("sigma_ReD (sqrt C00)", sig_re)
P("sigma_ImD (sqrt C11)", sig_im)
P("cov correlation rho(C)", rho_cov, "%.10f")
P("sigma_|D| (delta method)", sig_abs)
P("sigma_arg (delta method) (rad)", sig_arg)
P("sigma_arg / (sigma_|D|/|D_true|)  [identity check]",
  sig_arg / (sig_abs / abs(D_true)), "%.12f")
print()
print("exact 2x2 covariance eigen-decomposition (the ellipse in (Re D, Im D)):")
P("  lambda_min(C)", float(lam[0]))
P("  lambda_max(C)", float(lam[1]))
P("  semi-axis sqrt(lambda_min)  [well-determined]", math.sqrt(float(lam[0])))
P("  semi-axis sqrt(lambda_max)  [worst-determined]", math.sqrt(float(lam[1])))
P("  aspect ratio sqrt(lmax/lmin)", math.sqrt(float(lam[1] / lam[0])), "%.12f")
P("  angle of worst-determined axis (deg)",
  math.degrees(math.atan2(vec[1, 1], vec[0, 1])) % 180.0, "%.6f")

# ---------------------------------------------------------------- (d) Monte Carlo


def monte_carlo(n_real, seed):
    """Noise added to the REAL record vector; the SAME estimator applied.

    r_noisy = r + e  (e real, sigma^2 I);  beta = (X'X)^-1 X' r_noisy.
    Identical M and X to the noiseless call above: no shortcut, no reweighting.
    """
    rng = np.random.default_rng(seed)
    out = np.empty((2, n_real))
    for start in range(0, n_real, N_CHUNK):
        m = min(N_CHUNK, n_real - start)
        e = rng.standard_normal((m, NSTEPS)) * SIGMA
        out[:, start:start + m] = np.linalg.solve(M, X.T @ (r[:, None] + e.T))
    return out[0] + 1j * out[1]


def report_mc(tag, n_real, seed):
    Dh = monte_carlo(n_real, seed)
    a_obs = float(np.std(np.abs(Dh), ddof=1))
    p_obs = float(np.std(np.angle(Dh), ddof=1))
    a_bias = float(np.mean(np.abs(Dh)) - abs(D_true))
    p_bias = float(np.mean(np.angle(Dh)) - arg_true)
    se_std = 1.0 / math.sqrt(2.0 * (n_real - 1))
    print()
    print("Monte Carlo N = %d, seed %d, sigma = %.1e, noise on r_n only"
          % (n_real, seed, SIGMA))
    P(f"  [{tag}] sample std |D_hat|  (observed)", a_obs)
    P(f"  [{tag}] sample std arg D_hat (observed, rad)", p_obs)
    P(f"  [{tag}] predicted sigma_|D|", sig_abs)
    P(f"  [{tag}] predicted sigma_arg", sig_arg)
    P(f"  [{tag}] ratio observed/predicted sigma_|D|", a_obs / sig_abs, "%.6f")
    P(f"  [{tag}] ratio observed/predicted sigma_arg", p_obs / sig_arg, "%.6f")
    P(f"  [{tag}] bias |D_hat|", a_bias)
    P(f"  [{tag}] bias arg D_hat (rad)", p_bias)
    P(f"  [{tag}] bias/predicted sigma, |D|", a_bias / sig_abs, "%.6f")
    P(f"  [{tag}] bias/predicted sigma, arg", p_bias / sig_arg, "%.6f")
    P(f"  [{tag}] sigma_arg*|D_true|/sigma_|D|  [analytic identity]",
      p_obs * abs(D_true) / a_obs, "%.6f")
    P(f"  [{tag}] sampling unc. of a std estimate 1/sqrt(2(N-1))", se_std, "%.6f")
    P(f"  [{tag}] (ratio-1)/sampling unc., sigma_|D|",
      (a_obs / sig_abs - 1.0) / se_std, "%.6f")
    P(f"  [{tag}] (ratio-1)/sampling unc., sigma_arg",
      (p_obs / sig_arg - 1.0) / se_std, "%.6f")
    return a_obs, p_obs


print()
print("-- (d) Monte Carlo: same sigma, same record-domain injection, same estimator")
mc400_abs, mc400_arg = report_mc("N=400", 400, SEED_MC400)
mc4000_abs, mc4000_arg = report_mc("N=4000", 4000, SEED_MC4000)

# ---------------------------------------------------------------- (e) noise cov
rng_z = np.random.default_rng(SEED_Z)
Z = np.empty((N_Z_REAL, N_Z), dtype=complex)
for start in range(0, N_Z_REAL, N_CHUNK):
    m = min(N_CHUNK, N_Z_REAL - start)
    rr = rng_z.standard_normal((m, N_Z))        # pure white noise, no signal
    Z[start:start + m] = rr + 1j * hilbert_fft(rr)

Cz = (Z.conj().T @ Z) / (N_Z_REAL - 1)          # E[z z^H]; sigma^2 = 1 => units sigma^2
diag_mean = float(np.mean(np.real(np.diag(Cz))))
lambda_z = np.linalg.eigvalsh(Cz)
tol = float(lambda_z[-1]) * 1e-10
rank_z = int(np.sum(lambda_z > tol))
off = Cz - np.diag(np.diag(Cz))
off_max = float(np.max(np.abs(off)))
count4 = int(np.sum(np.abs(lambda_z - 4.0) < 2e-1))
count0 = int(np.sum(np.abs(lambda_z) < 1e-6))
nz = lambda_z[lambda_z > tol]

print()
print("-- (e) covariance of the analytic signal of WHITE NOISE (no signal) -------")
print("z = r + 1j*H(r), r white real unit variance; N_Z = %d, realisations = %d"
      % (N_Z, N_Z_REAL))
P("mean of diag Cov(z)  [units of sigma^2]", diag_mean, "%.10f")
P("2*(1 - 1/N_Z)  [closed form]", 2.0 * (1.0 - 1.0 / N_Z), "%.10f")
P("var Re z  [units of sigma^2]", float(np.mean(np.real(Z) ** 2)), "%.10f")
P("var Im z  [units of sigma^2]", float(np.mean(np.imag(Z) ** 2)), "%.10f")
P("max |off-diagonal| of Cov(z)  [units of sigma^2]", off_max, "%.10f")
P("mean |off-diagonal| of Cov(z) [units of sigma^2]", float(np.mean(np.abs(off))), "%.10f")
P("lambda_max(Cov z)  [units of sigma^2]", float(lambda_z[-1]), "%.10f")
P("lambda_2nd largest  [units of sigma^2]", float(lambda_z[-2]), "%.10f")
P("lambda_2nd smallest [units of sigma^2]", float(lambda_z[1]), "%.10f")
P("lambda_min(Cov z)  [units of sigma^2]", float(lambda_z[0]), "%.10f")
print(f"{'rank of Cov(z) at tol = lam_max*1e-10':<58s} {rank_z}  of {N_Z}")
print(f"{'closed-form rank N_Z/2 + 1':<58s} {N_Z // 2 + 1}")
print(f"{'closed-form count of zero eigenvalues N_Z/2 - 1':<58s} {N_Z // 2 - 1}")
print(f"{'nonzero eigenvalues of the SAMPLE Cov(z): min/max':<58s} "
      f"{float(nz.min()):.6f} / {float(nz.max()):.6f}")
print(f"{'  ... of which within 20% of 4 sigma^2':<58s} {count4} of {nz.size}")
print("  (finite-sample spread: an estimator of a 256-dim covariance from 4000")
print("  draws scatters its eigenvalues by ~sqrt(d/R) = %.3f, so the SAMPLE" % math.sqrt(N_Z / N_Z_REAL))
print("  spectrum locates the 4/1/0 triple only to that accuracy; the exact")
print("  spectrum is computed from the operator itself below.)")
P("diag factor of Cov(z) in units sigma^2 = 2(1-1/N)", diag_mean, "%.10f")
P("std factor sqrt(diag factor)", math.sqrt(diag_mean), "%.10f")
print()
print("exact analytic spectrum for the record length actually used, N = 3200:")
print("  the multiplier of (I + jH) is 2 on the 1599 positive-frequency bins,")
print("  0 on the 1599 negative-frequency bins, 1 at DC and at Nyquist, so the")
print("  eigenvalues of Cov(z) are 4 sigma^2 (x1599), sigma^2 (x2), 0 (x1599),")
print("  rank = 1601 = N/2 + 1, and the diagonal factor is 2(1-1/3200) = %.10f"
      % (2.0 * (1.0 - 1.0 / 3200)))
print("degrees of freedom of a REAL record of length N = 3200:")
print("  DC: 1 real dof.   Nyquist: 1 real dof.   every other bin: 2 real dof.")
print("  1599*2 + 1 + 1 = %d = N  ->  the two edge bins are single-dof bins:" % (1599 * 2 + 2))
print("  the analytic route maps them with multiplier 1, not 2, so they carry no")
print("  quadrature pair and are exactly the source of the rank deficiency.")
print(f"{'is Cov(z) of white noise equal to sigma^2 I ?':<58s} NO")
print()
print("EXACT covariance of z from the OPERATOR, N_Z = %d, no sampling involved:" % N_Z)
Hmat = hilbert_fft(np.eye(N_Z)).T               # the real Hilbert matrix
Aop = np.eye(N_Z) + 1j * Hmat                   # (I + jH)
Cex = Aop @ Aop.conj().T                        # = (I+jH)(I+jH)^H, sigma^2 = 1
lex = np.linalg.eigvalsh(Cex)
tol_ex = float(lex[-1]) * 1e-10
rank_ex = int(np.sum(lex > tol_ex))
ex_off = Cex - np.diag(np.diag(Cex))
P("  exact diag of Cov(z) (units sigma^2)", float(np.mean(np.real(np.diag(Cex)))), "%.12f")
P("  exact max |off-diagonal| (units sigma^2)", float(np.max(np.abs(ex_off))), "%.10f")
P("  exact lambda_max", float(lex[-1]), "%.12f")
P("  exact lambda_2nd largest", float(lex[-2]), "%.12f")
P("  exact lambda_2nd smallest", float(lex[1]), "%.12f")
P("  exact lambda_min", float(lex[0]), "%.12f")
print(f"{'  exact rank at tol = lam_max*1e-10':<56s} {rank_ex}  of {N_Z}  (= N_Z/2 + 1)")
P("  exact count at 4 sigma^2 (|lam-4|<1e-9)", float(np.sum(np.abs(lex - 4.0) < 1e-9)), "%d")
P("  exact count at 1 sigma^2 (|lam-1|<1e-9)", float(np.sum(np.abs(lex - 1.0) < 1e-9)), "%d")
P("  exact count at 0 sigma^2 (|lam|<1e-9)", float(np.sum(np.abs(lex) < 1e-9)), "%d")

# ---------------------------------------------------------------- (f) edges
print()
print("-- (f) finite-record Hilbert edge effects ---------------------------------")
print("H(s) by FFT on the record (circular) vs by FFT on the extended template:")
for mult in (2, 4, 8, 16):
    n_pad = mult * NSTEPS
    qq = hilbert_fft(ricker(np.arange(n_pad) * DT, T0, F_PULSE))[:NSTEPS]
    print("  pad x%-3d (%6d samples):  sum q^2 = %.6f   max|q_circ - q_ext| = %.3e"
          % (mult, n_pad, float(np.sum(qq * qq)), float(np.max(np.abs(qq - q_circ)))))
dev = np.abs(q_circ - q_ext)
n_edge = int(round(0.02 * NSTEPS))
print(f"{'samples in the first/last 2%':<58s} {n_edge}")
P("max |q_circ - q_ext| over the record", float(dev.max()), "%.3e")
P("max |q_circ - q_ext| / max|q_ext|  [normalised]", float(dev.max() / np.max(np.abs(q_ext))), "%.3e")
P("max |q_circ - q_ext| over first 2% of samples", float(dev[:n_edge].max()), "%.3e")
P("max |q_circ - q_ext| over last 2% of samples", float(dev[-n_edge:].max()), "%.3e")
P("mean |q_circ - q_ext| over the record", float(dev.mean()), "%.3e")
P("sum q_circ^2 - sum q_ext^2  [energy error of the circular route]", sqq_circ - sqq_ext, "%.6e")
P("(sum q_circ^2 - sum q_ext^2)/sum q_ext^2", (sqq_circ - sqq_ext) / sqq_ext, "%.6e")

# ---------------------------------------------------------------- (g) doc checks
print()
print("-- (g) the earlier section's numbers, checked rather than adjusted ---------")
print("the earlier section quotes sigma_arg = 4.6068e-4, sigma_|H| = 2.8562e-4,")
print("with |H| = 0.6200 and NO recorded sigma:")
P("4.6068e-4 * 0.6200", DOC_SIGMA_ARG * H_MAG)
P("|4.6068e-4*0.6200 - 2.8562e-4|", abs(DOC_SIGMA_ARG * H_MAG - DOC_SIGMA_ABS), "%.3e")
P("4.6068e-4 / 2.8562e-4   [should be 1/0.6200]", DOC_SIGMA_ARG / DOC_SIGMA_ABS, "%.6f")
P("1/0.6200", 1.0 / H_MAG, "%.6f")
P("sigma implied by 2.8562e-4 = 2.8562e-4*sqrt(100.9439)", DOC_SIGMA_ABS * math.sqrt(DOC_SPP))
P("this script's sigma_|D|/sigma   (sigma = 1e-3)", sig_abs / SIGMA, "%.10f")
P("scale factor DOC_SIGMA_ABS/(sigma_|D|/sigma)", DOC_SIGMA_ABS / (sig_abs / SIGMA), "%.6f")
P("this sigma_|D| * scale factor  [= 2.8562e-4 ?]",
  sig_abs * (DOC_SIGMA_ABS / (sig_abs / SIGMA)), "%.6e")
P("DOC_MC_ABS_400 / DOC_SIGMA_ABS", DOC_MC_ABS_400 / DOC_SIGMA_ABS, "%.6f")
P("DOC_MC_ARG_400 / DOC_SIGMA_ARG", DOC_MC_ARG_400 / DOC_SIGMA_ARG, "%.6f")
P("this run, MC N=400 : sigma_|D| / predicted", mc400_abs / sig_abs, "%.6f")
P("this run, MC N=400 : sigma_arg / predicted", mc400_arg / sig_arg, "%.6f")
P("this run, MC N=4000: sigma_|D| / predicted", mc4000_abs / sig_abs, "%.6f")
P("this run, MC N=4000: sigma_arg / predicted", mc4000_arg / sig_arg, "%.6f")
print()
print("summary of reproductions:")
print("  template energy sum(s^2) reproduces 100.9439      : %s" % (abs(spp - DOC_SPP) < 5e-5))
print("  extended quadrature energy reproduces 100.9431    : %s" % (abs(sqq_ext - DOC_SQQ) < 5e-5))
print("  circular FFT quadrature energy equals Spp         : %s" % (abs(sqq_circ - spp) < 1e-9))
print("  cross term zero to 15 dp (|.| < 1e-14)            : %s"
      % (max(abs(spq_ext), abs(spq_circ)) < 1e-14))
print("  cond(X'X) within 1e-5 of unity (extended design)   : %s" % (abs(cond_M - 1.0) < 1e-5))
print("  identity sigma_arg = sigma_|D|/|D| to 1e-5        : %s"
      % (abs(sig_arg / (sig_abs / abs(D_true)) - 1.0) < 1e-5))
print("  [it holds exactly iff Sqq = Spp; the measured deviation %.2e is half"
      % (sig_arg / (sig_abs / abs(D_true)) - 1.0))
print("   the quadrature deficit (Spp-Sqq)/Spp = %.2e]" % ((spp - sqq_ext) / spp))
print("  earlier pair internally consistent (x0.6200)      : %s"
      % (abs(DOC_SIGMA_ARG * H_MAG - DOC_SIGMA_ABS) < 1e-8))
print("=" * 78)
