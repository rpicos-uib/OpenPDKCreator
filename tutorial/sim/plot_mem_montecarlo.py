"""Reduces tutorial/sim/mem_mc_single.txt and mem_mc_pair.txt (real
ngspice output, one line per Monte Carlo trial, produced by running
tutorial/sim/schematic/mem_mc_single.sch and mem_mc_pair.sch's own
embedded dowhile/reset loops -- see those files' code_shown blocks)
into summary statistics and a histogram figure.

Each line is a single real current reading (V=0.5V dead-zone read,
state frozen at InitialState=0.5) from one Monte Carlo trial -- not a
time series, so no column selection is needed here the way the other
plot_*.py scripts in this directory need for wrdata's (time, value)
pairs.
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

single_i = -np.loadtxt("/foss/designs/openmempdk/tutorial/sim/mem_mc_single.txt")
pair_i = -np.loadtxt("/foss/designs/openmempdk/tutorial/sim/mem_mc_pair.txt")
N_SINGLE = len(single_i)
N_PAIRS = len(pair_i)

single_g = single_i / 0.5
pair_g = pair_i / 0.5


def stats(g):
    mean, std = g.mean(), g.std(ddof=1)
    return mean, std, 100.0 * std / mean


single_mean, single_std, single_cv = stats(single_g)
pair_mean, pair_std, pair_cv = stats(pair_g)
predicted_pair_cv = single_cv / np.sqrt(2)

report = f"""Real ngspice Monte Carlo, run from real xschem schematics
(tutorial/sim/schematic/mem_mc_single.sch, mem_mc_pair.sch), Ron/Roff
drawn independently per device at +/-5% relative sigma via ngspice's
own agauss(), setseed for reproducibility. V=0.5V dead-zone read,
InitialState=0.5, tt-corner thresholds (models/tt/mem.spice).

Single MEM (N={N_SINGLE}):
  mean(G)  = {single_mean * 1e6:.4f} uS
  std(G)   = {single_std * 1e6:.4f} uS
  CV       = {single_cv:.3f} %  (relative std)

MEMPAR pair, N=2 (N={N_PAIRS} pairs):
  mean(G)  = {pair_mean * 1e6:.4f} uS  (~= 2x single mean, as expected)
  std(G)   = {pair_std * 1e6:.4f} uS
  CV       = {pair_cv:.3f} %  (relative std)

Predicted CV for 2 i.i.d. devices in parallel: {single_cv:.3f} / sqrt(2)
  = {predicted_pair_cv:.3f} %  (observed: {pair_cv:.3f} %)
"""
print(report)
with open("/foss/designs/openmempdk/tutorial/sim/mem_montecarlo_stats.txt", "w") as f:
    f.write(report)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 4.0), dpi=150)

ax1.hist(single_g * 1e6, bins=24, alpha=0.6, label=f"single MEM (N={N_SINGLE})",
         color="#1f77b4", density=True)
ax1.hist(pair_g * 1e6, bins=24, alpha=0.6, label=f"MEMPAR, N=2 (N={N_PAIRS} pairs)",
         color="#ff7f0e", density=True)
ax1.set_xlabel(r"$G$ [$\mu$S]")
ax1.set_ylabel("probability density")
ax1.set_title("Absolute conductance")
ax1.legend(loc="upper right", fontsize=7)
ax1.grid(alpha=0.3)

ax2.hist(single_g / single_mean, bins=24, alpha=0.6,
         label=f"single (CV={single_cv:.2f}%)", color="#1f77b4", density=True)
ax2.hist(pair_g / pair_mean, bins=24, alpha=0.6,
         label=f"pair (CV={pair_cv:.2f}%)", color="#ff7f0e", density=True)
ax2.set_xlabel(r"$G / \mathrm{mean}(G)$")
ax2.set_title("Same data, normalized by population mean")
ax2.legend(loc="upper right", fontsize=7)
ax2.grid(alpha=0.3)

fig.suptitle("Real ngspice Monte Carlo, run from real xschem schematics:\n"
              "single MEM vs. MEMPAR (N=2), 5% relative sigma on Ron/Roff",
              fontsize=11)
fig.tight_layout()
fig.savefig("/foss/designs/openmempdk/tutorial/figures/29_mem_montecarlo_hist.png")
print("wrote 29_mem_montecarlo_hist.png")
