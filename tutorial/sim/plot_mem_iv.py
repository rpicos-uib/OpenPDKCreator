import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# wrdata writes (x, y1, x, y2) pairs -- columns 0 and 3 are voltage and current.
low = np.loadtxt("/foss/designs/openmempdk/tutorial/_sim_scratch/mem_low.txt")
high = np.loadtxt("/foss/designs/openmempdk/tutorial/_sim_scratch/mem_high.txt")

fig, ax = plt.subplots(figsize=(5.2, 4.0), dpi=150)
ax.plot(low[:, 0], low[:, 3] * 1e6, label="InitialState = 0.1 (mostly Roff)", color="#d62728")
ax.plot(high[:, 0], high[:, 3] * 1e6, label="InitialState = 0.9 (mostly Ron)", color="#2ca02c")
ax.set_xlabel("V(TE) [V]")
ax.set_ylabel(r"$I$ [$\mu$A]")
ax.set_title("MEM: real ngspice DC sweep, tt corner")
ax.axhline(0, color="#999999", linewidth=0.6)
ax.axvline(0, color="#999999", linewidth=0.6)
ax.legend(loc="upper left", fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("/foss/designs/openmempdk/tutorial/figures/22_mem_iv_sweep.png")
print("wrote 22_mem_iv_sweep.png")
