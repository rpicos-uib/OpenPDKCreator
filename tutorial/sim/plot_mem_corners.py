import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# wrdata writes (x, y1) pairs -- columns 0 and 3 (see plot_mem_iv.py) are
# voltage and current for a single-vector wrdata call like these decks use.
CORNERS = [
    ("tt", "#1f77b4", "tt (Ron=10k Roff=1M Vset=1.0V Ton=Toff=10n)"),
    ("ff", "#2ca02c", "ff (Ron=8k Roff=800k Vset=0.9V Ton=Toff=5n)"),
    ("ss", "#d62728", "ss (Ron=12k Roff=1.2M Vset=1.1V Ton=15n Toff=20n)"),
]

fig, ax = plt.subplots(figsize=(6.0, 4.4), dpi=150)
for corner, color, label in CORNERS:
    data = np.loadtxt(f"/foss/designs/openmempdk/tutorial/sim/mem_corner_{corner}_xschem.txt")
    v, i = data[:, 1], data[:, 3]
    ax.plot(v, i * 1e6, color=color, label=label, linewidth=1.2)

ax.set_xlabel("V(TE) [V]")
ax.set_ylabel(r"$I$ [$\mu$A]")
ax.set_title("MEM: real ngspice transient, tt/ff/ss corners, 1 MHz sine")
ax.axhline(0, color="#999999", linewidth=0.6)
ax.axvline(0, color="#999999", linewidth=0.6)
ax.legend(loc="upper left", fontsize=7)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("/foss/designs/openmempdk/tutorial/figures/30_mem_corners_overlay.png")
print("wrote 30_mem_corners_overlay.png")
