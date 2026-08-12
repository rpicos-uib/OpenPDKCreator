import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

single = np.loadtxt("/foss/designs/openmempdk/tutorial/sim/mempar_single.txt")
par = np.loadtxt("/foss/designs/openmempdk/tutorial/sim/mempar_par.txt")

# wrdata writes (time, V(te), time, i) for a .tran run -- column 1 is
# the real swept voltage, not column 0 (time).
fig, ax = plt.subplots(figsize=(5.2, 4.0), dpi=150)
ax.plot(single[:, 1], single[:, 3] * 1e6, label="single MEM", color="#1f77b4")
ax.plot(par[:, 1], par[:, 3] * 1e6, label="MEMPAR, N=2", color="#ff7f0e")
ax.set_xlabel("V(TE) [V]")
ax.set_ylabel(r"$I$ [$\mu$A]")
ax.set_title("MEM vs. MEMPAR (N=2): real ngspice, PWL ramp\nheld in the dead zone, InitialState = 0.5, tt corner")
ax.axhline(0, color="#999999", linewidth=0.6)
ax.axvline(0, color="#999999", linewidth=0.6)
ax.legend(loc="upper left", fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("/foss/designs/openmempdk/tutorial/figures/26_mempar_iv_sweep.png")
print("wrote 26_mempar_iv_sweep.png")
