import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# wrdata writes (x, y1, x, y2) pairs -- columns 0 and 3 are voltage and current.
data = np.loadtxt("/foss/designs/openmempdk/tutorial/sim/mem_hyst.txt")
v, i = data[:, 1], data[:, 3]

fig, ax = plt.subplots(figsize=(5.2, 4.0), dpi=150)
ax.plot(v, i * 1e6, color="#1f77b4")
ax.set_xlabel("V(TE) [V]")
ax.set_ylabel(r"$I$ [$\mu$A]")
ax.set_title("MEM: real ngspice transient, tt corner, 1 MHz sine")
ax.axhline(0, color="#999999", linewidth=0.6)
ax.axvline(0, color="#999999", linewidth=0.6)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("/foss/designs/openmempdk/tutorial/figures/25_mem_iv_sweep.png")
print("wrote 25_mem_iv_sweep.png")
